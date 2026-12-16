from pathlib import Path

from aws_cdk import (
    Stack,
    Duration,
    BundlingOptions,
    CfnOutput,
    SecretValue,
    Annotations,
    triggers,
    aws_ec2 as ec2,
    aws_rds as rds,
    aws_s3 as s3,
    aws_cognito as cognito,
    aws_iam as iam,
    aws_lambda as _lambda,
    aws_apigatewayv2 as apigwv2,
    aws_apigatewayv2_integrations as apigwv2_integrations,
    aws_apigatewayv2_authorizers as apigwv2_authorizers,
    aws_cloudfront as cloudfront,
    aws_cloudfront_origins as origins,
    aws_s3_deployment as s3deploy,
    aws_ecr_assets as ecr_assets,
    aws_s3_notifications as s3n,
    aws_certificatemanager as acm,
    aws_route53 as route53,
    aws_route53_targets as route53_targets,
    aws_ses as ses,
    aws_sqs as sqs,
    aws_lambda_event_sources as lambda_event_sources,
)

from constructs import Construct

from stacks.kerjaready_domain_stack import DOMAIN_NAME, WWW_DOMAIN_NAME

PG_VERSION = "16.14"
GOOGLE_CLIENT_ID = "652526367677-cuaork6oth7a82vdcuat7dqgac9l7cal.apps.googleusercontent.com"
GOOGLE_CLIENT_SECRET_NAME = "kerjaready-google-client-secret"
WEB_APP_URLS = ["http://localhost:5173"]
SITE_URL = f"https://{DOMAIN_NAME}"
EMAIL_FROM_ADDRESS = f"noreply@{DOMAIN_NAME}"
EMAIL_FROM = f"KerjaReady <{EMAIL_FROM_ADDRESS}>"
EMAIL_CONFIGURATION_SET_NAME = "kerjaready-email"
DMARC_POLICY = "v=DMARC1; p=none;"
DATABASE_NAME = "kerjaready"
# Use the model's global cross-Region inference profile.
GUIDANCE_MODEL = "anthropic.claude-haiku-4-5-20251001-v1:0"
FUNCTIONS_DIR = Path(__file__).resolve().parents[2] / "backend" / "functions"
LAYERS_DIR = Path(__file__).resolve().parents[2] / "backend" / "layers"
FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
CLOUDFRONT_FUNCTIONS_DIR = Path(__file__).resolve().parents[1] / "cloudfront-functions"

class KerjaReadyStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        hosted_zone: route53.IHostedZone,
        certificate: acm.ICertificate,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Keep Aurora in isolated subnets without a NAT gateway.
        vpc = ec2.Vpc(
            self,
            "Vpc",
            max_azs=2,
            nat_gateways=0,
            subnet_configuration=[
                ec2.SubnetConfiguration(
                    name="db",
                    subnet_type=ec2.SubnetType.PRIVATE_ISOLATED,
                    cidr_mask=24,
                )
            ],
        )

        # Run Aurora Serverless v2 PostgreSQL with the Data API enabled.
        self.cluster = rds.DatabaseCluster(
            self,
            "Database",
            engine=rds.DatabaseClusterEngine.aurora_postgres(version=rds.AuroraPostgresEngineVersion.of(PG_VERSION, "16")),
            writer=rds.ClusterInstance.serverless_v2("writer"),
            serverless_v2_min_capacity=0,
            serverless_v2_max_capacity=2,
            vpc=vpc,
            vpc_subnets=ec2.SubnetSelection(subnet_type=ec2.SubnetType.PRIVATE_ISOLATED),
            credentials=rds.Credentials.from_generated_secret("kr_admin"),
            default_database_name=DATABASE_NAME,
            enable_data_api=True,
            storage_encrypted=True,
        )

        # Store uploaded resumes in a private S3 bucket.
        self.resume_bucket = s3.Bucket(
            self,
            "ResumeBucket",
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            encryption=s3.BucketEncryption.S3_MANAGED,
            enforce_ssl=True,
        )

        # Store the built frontend in a private S3 bucket.
        self.frontend_bucket = s3.Bucket(
            self,
            "FrontendBucket",
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            encryption=s3.BucketEncryption.S3_MANAGED,
            enforce_ssl=True,
        )

        # Redirect the www hostname to the primary site at the edge.
        redirect_www_function = cloudfront.Function(
            self,
            "RedirectWwwFunction",
            function_name="kerjaready-redirect-www",
            comment=f"Redirects {WWW_DOMAIN_NAME} to {SITE_URL}",
            runtime=cloudfront.FunctionRuntime.JS_2_0,
            code=cloudfront.FunctionCode.from_file(file_path=str(CLOUDFRONT_FUNCTIONS_DIR / "redirect-www.js")),
        )

        # Serve the private frontend bucket through CloudFront over HTTPS.
        self.frontend_distribution = cloudfront.Distribution(
            self,
            "FrontendDistribution",
            comment="kerjaready-frontend",
            default_root_object="index.html",
            price_class=cloudfront.PriceClass.PRICE_CLASS_200,
            domain_names=[DOMAIN_NAME, WWW_DOMAIN_NAME],
            certificate=certificate,
            minimum_protocol_version=cloudfront.SecurityPolicyProtocol.TLS_V1_2_2021,
            default_behavior=cloudfront.BehaviorOptions(
                origin=origins.S3BucketOrigin.with_origin_access_control(self.frontend_bucket),
                viewer_protocol_policy=cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
                cache_policy=cloudfront.CachePolicy.CACHING_OPTIMIZED,
                response_headers_policy=cloudfront.ResponseHeadersPolicy.SECURITY_HEADERS,
                function_associations=[
                    cloudfront.FunctionAssociation(
                        function=redirect_www_function,
                        event_type=cloudfront.FunctionEventType.VIEWER_REQUEST,
                    )
                ],
            ),
            # Serve index.html for frontend routes without a matching S3 object.
            error_responses=[
                cloudfront.ErrorResponse(
                    http_status=status,
                    response_http_status=200,
                    response_page_path="/index.html",
                    ttl=Duration.seconds(0),
                )
                for status in (403, 404)
            ],
        )

        # Point the primary and www DNS records to CloudFront.
        site_target = route53.RecordTarget.from_alias(route53_targets.CloudFrontTarget(self.frontend_distribution))
        for record_id, record_name in (("Site", DOMAIN_NAME), ("Www", WWW_DOMAIN_NAME)):
            route53.ARecord(self, f"{record_id}ARecord", zone=hosted_zone, record_name=record_name, target=site_target)
            route53.AaaaRecord(
                self, f"{record_id}AaaaRecord", zone=hosted_zone, record_name=record_name, target=site_target
            )

        frontend_url = f"https://{self.frontend_distribution.distribution_domain_name}"
        web_app_urls = [*WEB_APP_URLS, SITE_URL, frontend_url]

        # Deploy the built frontend to S3 and invalidate the CloudFront cache.
        if (FRONTEND_DIST / "index.html").exists():
            s3deploy.BucketDeployment(
                self,
                "FrontendDeployment",
                sources=[s3deploy.Source.asset(str(FRONTEND_DIST))],
                destination_bucket=self.frontend_bucket,
                distribution=self.frontend_distribution,
                distribution_paths=["/*"],
                memory_limit=512,
            )
        else:
            Annotations.of(self).add_warning(
                "frontend/dist not found. Run npm run build in frontend before cdk deploy."
            )

        # Share database settings with Lambdas that use the Data API.
        data_api_environment = {
            "CLUSTER_ARN": self.cluster.cluster_arn,
            "SECRET_ARN": self.cluster.secret.secret_arn,
            "DATABASE_NAME": DATABASE_NAME,
        }

        # Create the database record for a newly registered user.
        create_user_record_function = self._create_python_function(
            "CreateUserRecordFunction",
            "create-user-record",
            timeout=Duration.minutes(3),
            environment=data_api_environment,
        )
        self.cluster.grant_data_api_access(create_user_record_function)

        # Validate new registrations before Cognito creates the account.
        validate_registration_function = self._create_python_function(
            "ValidateRegistrationFunction",
            "validate-registration",
            timeout=Duration.seconds(5),
            memory_size=512,
        )

        # Complete registration after Cognito confirms the user.
        complete_registration_function = self._create_python_function(
            "CompleteRegistrationFunction",
            "complete-registration",
            timeout=Duration.seconds(5),
            memory_size=512,
            environment={
                "CREATE_USER_RECORD_FUNCTION_NAME": create_user_record_function.function_name,
            },
        )
        create_user_record_function.grant_invoke(complete_registration_function)

        # Use wildcard pool ARNs to avoid a dependency cycle with the Cognito triggers.
        complete_registration_function.add_to_role_policy(
            iam.PolicyStatement(
                actions = ["cognito-idp:AdminAddUserToGroup", "cognito-idp:AdminGetUser"],
                resources=[
                    self.format_arn(service="cognito-idp", resource="userpool",resource_name="*")
                ],
            )
        )

        validate_registration_function.add_to_role_policy(
            iam.PolicyStatement(
                actions=["cognito-idp:ListUsers", "cognito-idp:AdminLinkProviderForUser"],
                resources=[
                    self.format_arn(service="cognito-idp", resource="userpool", resource_name="*")
                ],
            )
        )

        # Configure Cognito sign-up, email verification, and recovery.
        self.user_pool = cognito.UserPool(
            self,
            "KerjaReadyUserPool",
            self_sign_up_enabled=True,
            sign_in_aliases=cognito.SignInAliases(email=True),
            sign_in_case_sensitive=False,
            auto_verify=cognito.AutoVerifiedAttrs(email=True),
            keep_original=cognito.KeepOriginalAttrs(email=True),
            account_recovery=cognito.AccountRecovery.EMAIL_ONLY,
            standard_attributes=cognito.StandardAttributes(
                email=cognito.StandardAttribute(required=True, mutable=True),
                fullname=cognito.StandardAttribute(required=True, mutable=True),
            ),
            custom_attributes={
                "account_type": cognito.StringAttribute(min_len=1, max_len=20, mutable=False),
                "company_name": cognito.StringAttribute(min_len=1, max_len=150, mutable=True),
            },
            password_policy=cognito.PasswordPolicy(
                min_length=8,
                require_lowercase=True,
                require_uppercase=True,
                require_digits=True,
                require_symbols=True,
            ),
            user_verification=cognito.UserVerificationConfig(
                email_style=cognito.VerificationEmailStyle.CODE,
                email_subject="Your KerjaReady verification code",
                email_body="Your KerjaReady verification code is {####}. Enter it to finish creating your account",
            ),
            lambda_triggers=cognito.UserPoolTriggers(
                pre_sign_up=validate_registration_function,
                post_confirmation=complete_registration_function,
            ),
        )

        # Provide the Cognito domain for Google sign-in redirects.
        self.user_pool_domain = self.user_pool.add_domain(
            "KerjaReadyUserPoolDomain",
            cognito_domain = cognito.CognitoDomainOptions(domain_prefix="kerjaready"),
        )

        # Connect Google sign-in and map profile attributes to Cognito.
        google_provider = cognito.UserPoolIdentityProviderGoogle(
            self,
            "GoogleIdentityProvider",
            user_pool = self.user_pool,
            client_id = GOOGLE_CLIENT_ID,
            client_secret_value = SecretValue.secrets_manager(GOOGLE_CLIENT_SECRET_NAME),
            scopes=["openid","email","profile"],
            attribute_mapping=cognito.AttributeMapping(
                email=cognito.ProviderAttribute.GOOGLE_EMAIL,
                email_verified=cognito.ProviderAttribute.GOOGLE_EMAIL_VERIFIED,
                fullname=cognito.ProviderAttribute.GOOGLE_NAME,
            )
        )

        # Configure the web client's sign-in flows and profile permissions.
        client_read_attributes = (
            cognito.ClientAttributes()
            .with_standard_attributes(email=True, email_verified=True, fullname=True)
            .with_custom_attributes("account_type", "company_name")
        )
        client_write_attributes = (
            cognito.ClientAttributes()
            .with_standard_attributes(email=True, fullname=True)
            .with_custom_attributes("account_type", "company_name")
        )

        self.user_pool_client = self.user_pool.add_client(
            "WebClient",
            generate_secret=False,
            auth_flows=cognito.AuthFlow(user_srp=True),
            o_auth=cognito.OAuthSettings(
                flows=cognito.OAuthFlows(authorization_code_grant=True),
                scopes=[
                    cognito.OAuthScope.OPENID,
                    cognito.OAuthScope.EMAIL,
                    cognito.OAuthScope.PROFILE,
                ],
                callback_urls=[f"{url}/auth/callback" for url in web_app_urls],
                logout_urls=[f"{url}/sign-in" for url in web_app_urls],
            ),
            supported_identity_providers=[
                cognito.UserPoolClientIdentityProvider.COGNITO,
                cognito.UserPoolClientIdentityProvider.GOOGLE,
            ],
            prevent_user_existence_errors=True,
            read_attributes=client_read_attributes,
            write_attributes=client_write_attributes,
        )
        self.user_pool_client.node.add_dependency(google_provider)

        # Create the candidate and recruiter groups used by API role checks.
        for group in ("candidate", "recruiter"):
            cognito.CfnUserPoolGroup(
                self,
                f"{group.capitalize()}Group",
                user_pool_id=self.user_pool.user_pool_id,
                group_name=group,
            )

        # Give the health-check Lambda access to the Data API.
        check_health_function = self._create_python_function(
            "CheckHealthFunction",
            "check-health",
            timeout=Duration.seconds(25),
            environment=data_api_environment,
        )
        self.cluster.grant_data_api_access(check_health_function)

        # Package shared API role checks and Data API helpers for Lambda.
        shared_layer = _lambda.LayerVersion(
            self,
            "SharedCodeLayer",
            layer_version_name="kerjaready-shared",
            code=_lambda.Code.from_asset(str(LAYERS_DIR/ "shared")),
            compatible_runtimes=[_lambda.Runtime.PYTHON_3_12],
            description="Shared API role checks and Data API helper",
        )

        # Require Cognito authentication by default and allow the web app origins.
        user_pool_authorizer = apigwv2_authorizers.HttpUserPoolAuthorizer(
            "CognitoUserPoolAuthorizer",
            self.user_pool,
            user_pool_clients=[self.user_pool_client],
        )

        self.http_api = apigwv2.HttpApi(
            self,
            "HttpApi",
            api_name="kerjaready-api",
            default_authorizer=user_pool_authorizer,
            cors_preflight=apigwv2.CorsPreflightOptions(
                allow_origins=web_app_urls,
                allow_methods=[
                    apigwv2.CorsHttpMethod.GET,
                    apigwv2.CorsHttpMethod.POST,
                    apigwv2.CorsHttpMethod.PUT,
                    apigwv2.CorsHttpMethod.DELETE,
                ],
                allow_headers=["authorization", "content-type"],
                max_age=Duration.days(1),
            ),
        )

        # Expose the health check without requiring sign-in.
        self.http_api.add_routes(
            path="/health",
            methods=[apigwv2.HttpMethod.GET],
            integration=apigwv2_integrations.HttpLambdaIntegration(
                "CheckHealthIntegration", check_health_function
            ),
            authorizer=apigwv2.HttpNoneAuthorizer(),
        )

        # Return the signed-in candidate's or recruiter's own profile.
        get_user_profile_function = self._create_python_function(
            "GetUserProfileFunction",
            "get-user-profile",
            timeout=Duration.seconds(29),
            environment=data_api_environment,
            layers=[shared_layer],
        )
        self.cluster.grant_data_api_access(get_user_profile_function)

        profile_integration = apigwv2_integrations.HttpLambdaIntegration(
            "GetUserProfileIntegration", get_user_profile_function
        )

        for role in ("candidate", "recruiter"):
            self.http_api.add_routes(
                path=f"/{role}/profile",
                methods=[apigwv2.HttpMethod.GET],
                integration=profile_integration,
            )

        # List target roles for the role picker.
        list_roles_function = self._create_python_function(
            "ListRolesFunction",
            "list-roles",
            timeout=Duration.seconds(29),
            environment=data_api_environment,
            layers=[shared_layer],
        )
        self.cluster.grant_data_api_access(list_roles_function)
        self.http_api.add_routes(
            path="/roles",
            methods=[apigwv2.HttpMethod.GET],
            integration=apigwv2_integrations.HttpLambdaIntegration("ListRolesIntegration", list_roles_function),
        )

        # Save or clear the candidate's target role.
        save_target_role_function = self._create_python_function(
            "SaveTargetRoleFunction",
            "save-target-role",
            timeout=Duration.seconds(29),
            environment=data_api_environment,
            layers=[shared_layer],
        )
        self.cluster.grant_data_api_access(save_target_role_function)
        self.http_api.add_routes(
            path="/candidate/target-role",
            methods=[apigwv2.HttpMethod.PUT],
            integration=apigwv2_integrations.HttpLambdaIntegration("SaveTargetRoleIntegration", save_target_role_function),
        )

        # Run resume rating and skill matching with ONNX models and LanguageTool.
        assess_resume_function = _lambda.DockerImageFunction(
            self,
            "AssessResumeFunction",
            function_name="kerjaready-assess-resume",
            code=_lambda.DockerImageCode.from_image_asset(
                str(FUNCTIONS_DIR / "assess-resume"),
                platform=ecr_assets.Platform.LINUX_AMD64,
            ),
            memory_size=3008,
            timeout=Duration.seconds(120),
        )

        # Prepare a direct S3 upload for the candidate's resume PDF.
        create_resume_upload_function = self._create_python_function(
            "CreateResumeUploadFunction",
            "create-resume-upload",
            timeout=Duration.seconds(29),
            environment={**data_api_environment, "RESUME_BUCKET_NAME": self.resume_bucket.bucket_name},
            layers=[shared_layer],
        )
        self.cluster.grant_data_api_access(create_resume_upload_function)
        self.resume_bucket.grant_put(create_resume_upload_function, "resumes/*")
        self.http_api.add_routes(
            path="/candidate/resumes",
            methods=[apigwv2.HttpMethod.POST],
            integration=apigwv2_integrations.HttpLambdaIntegration(
                "CreateResumeUploadIntegration", create_resume_upload_function
            ),
        )

        # Allow direct resume uploads from the web app origins.
        self.resume_bucket.add_cors_rule(
            allowed_methods=[s3.HttpMethods.POST],
            allowed_origins=web_app_urls,
            allowed_headers=["*"],
        )
        
        # Return the latest resume's status, ratings, and a one-hour PDF link.
        get_latest_resume_function = self._create_python_function(
            "GetLatestResumeFunction",
            "get-latest-resume",
            timeout=Duration.seconds(29),
            environment={**data_api_environment, "RESUME_BUCKET_NAME": self.resume_bucket.bucket_name},
            layers=[shared_layer],
        )
        self.cluster.grant_data_api_access(get_latest_resume_function)
        self.resume_bucket.grant_read(get_latest_resume_function, "resumes/*")
        self.http_api.add_routes(
            path="/candidate/resumes/latest",
            methods=[apigwv2.HttpMethod.GET],
            integration=apigwv2_integrations.HttpLambdaIntegration(
                "GetLatestResumeIntegration", get_latest_resume_function
            ),
        )
        
        # Return a past resume assessment by ID.
        self.http_api.add_routes(
            path="/candidate/resumes/{resume_id}",
            methods=[apigwv2.HttpMethod.GET],
            integration=apigwv2_integrations.HttpLambdaIntegration(
                "GetResumeByIdIntegration", get_latest_resume_function
            ),
        )

        # List the candidate's resume assessments, newest first.
        list_resumes_function = self._create_python_function(
            "ListResumesFunction",
            "list-resumes",
            timeout=Duration.seconds(29),
            environment=data_api_environment,
            layers=[shared_layer],
        )
        self.cluster.grant_data_api_access(list_resumes_function)
        self.http_api.add_routes(
            path="/candidate/resumes",
            methods=[apigwv2.HttpMethod.GET],
            integration=apigwv2_integrations.HttpLambdaIntegration(
                "ListResumesIntegration", list_resumes_function
            ),
        )

        # Compare the assessed resume's skills with the candidate's target role.
        get_skill_gap_function = self._create_python_function(
            "GetSkillGapFunction",
            "get-skill-gap",
            timeout=Duration.seconds(29),
            environment=data_api_environment,
            layers=[shared_layer],
        )
        self.cluster.grant_data_api_access(get_skill_gap_function)
        self.http_api.add_routes(
            path="/candidate/resumes/{resume_id}/skill-gap",
            methods=[apigwv2.HttpMethod.GET],
            integration=apigwv2_integrations.HttpLambdaIntegration(
                "GetSkillGapIntegration", get_skill_gap_function
            ),
        )
                
        # Process resumes in the background with a timeout below the stale-assessment threshold.
        process_resume_function = self._create_python_function(
            "ProcessResumeFunction",
            "process-resume",
            timeout=Duration.seconds(110),
            environment={
                **data_api_environment,
                "ASSESS_FUNCTION_NAME": assess_resume_function.function_name,
                # Resolve the stored PDF when a retry supplies only a resume ID.
                "RESUME_BUCKET_NAME": self.resume_bucket.bucket_name,
            },
            layers=[shared_layer],
        )
        # Leave assessment retries to the candidate's Retry action.
        process_resume_function.configure_async_invoke(retry_attempts=0)
        self.cluster.grant_data_api_access(process_resume_function)
        assess_resume_function.grant_invoke(process_resume_function)
        self.resume_bucket.grant_read(assess_resume_function, "resumes/*")
        # Start assessment when a resume PDF arrives in S3.
        self.resume_bucket.add_event_notification(
            s3.EventType.OBJECT_CREATED,
            s3n.LambdaDestination(process_resume_function),
            s3.NotificationKeyFilter(prefix="resumes/", suffix=".pdf"),
        )

        # Return the current stage of a resume assessment.
        get_resume_status_function = self._create_python_function(
            "GetResumeStatusFunction",
            "get-resume-status",
            timeout=Duration.seconds(29),
            environment=data_api_environment,
            layers=[shared_layer],
        )
        self.cluster.grant_data_api_access(get_resume_status_function)
        self.http_api.add_routes(
            path="/candidate/resumes/{resume_id}/status",
            methods=[apigwv2.HttpMethod.GET],
            integration=apigwv2_integrations.HttpLambdaIntegration(
                "GetResumeStatusIntegration", get_resume_status_function
            ),
        )

        # Restart a failed or stalled resume assessment.
        retry_resume_assessment_function = self._create_python_function(
            "RetryResumeAssessmentFunction",
            "retry-resume-assessment",
            timeout=Duration.seconds(29),
            environment={**data_api_environment, "PROCESS_FUNCTION_NAME": process_resume_function.function_name},
            layers=[shared_layer],
        )
        self.cluster.grant_data_api_access(retry_resume_assessment_function)
        process_resume_function.grant_invoke(retry_resume_assessment_function)
        self.http_api.add_routes(
            path="/candidate/resumes/{resume_id}/retry",
            methods=[apigwv2.HttpMethod.POST],
            integration=apigwv2_integrations.HttpLambdaIntegration(
                "RetryResumeAssessmentIntegration", retry_resume_assessment_function
            ),
        )

        # Bundle the Strands Agents SDK in a separate Lambda layer.
        guidance_agent_layer = _lambda.LayerVersion(
            self,
            "GuidanceAgentLayer",
            layer_version_name="kerjaready-guidance-agent",
            code=_lambda.Code.from_asset(
                str(LAYERS_DIR / "guidance-agent"),
                bundling=BundlingOptions(
                    image=_lambda.Runtime.PYTHON_3_12.bundling_image,
                    platform="linux/amd64",
                    command=["bash", "-c", "pip install --no-cache-dir -r requirements.txt -t /asset-output/python"],
                ),
            ),
            compatible_runtimes=[_lambda.Runtime.PYTHON_3_12],
            description="Strands Agents SDK for the guidance agent",
        )
        # Generate roadmaps and applicant insights in the background with filtered model inputs.
        run_guidance_agent_function = self._create_python_function(
            "RunGuidanceAgentFunction",
            "run-guidance-agent",
            timeout=Duration.minutes(5),
            memory_size=1024,
            environment={**data_api_environment, "GUIDANCE_MODEL_ID": f"global.{GUIDANCE_MODEL}"},
            layers=[shared_layer, guidance_agent_layer],
        )
        # Disable automatic retries to avoid duplicate model charges.
        run_guidance_agent_function.configure_async_invoke(retry_attempts=0)
        self.cluster.grant_data_api_access(run_guidance_agent_function)
        # Scope Bedrock permissions to this profile for local and cross-Region inference.
        guidance_profile = f"arn:aws:bedrock:{self.region}:{self.account}:inference-profile/global.{GUIDANCE_MODEL}"
        run_guidance_agent_function.add_to_role_policy(iam.PolicyStatement(
            actions=["bedrock:InvokeModel"],
            resources=[guidance_profile],
            conditions={"StringEquals": {"aws:RequestedRegion": self.region}},
        ))
        run_guidance_agent_function.add_to_role_policy(iam.PolicyStatement(
            actions=["bedrock:InvokeModel"],
            resources=[f"arn:aws:bedrock:{self.region}::foundation-model/{GUIDANCE_MODEL}"],
            conditions={"StringEquals": {
                "aws:RequestedRegion": self.region,
                "bedrock:InferenceProfileArn": guidance_profile,
            }},
        ))
        run_guidance_agent_function.add_to_role_policy(iam.PolicyStatement(
            actions=["bedrock:InvokeModel"],
            resources=[f"arn:aws:bedrock:::foundation-model/{GUIDANCE_MODEL}"],
            conditions={"StringEquals": {
                "aws:RequestedRegion": "unspecified",
                "bedrock:InferenceProfileArn": guidance_profile,
            }},
        ))

        # Return the roadmap for the latest assessed resume and target role.
        get_roadmap_function = self._create_python_function(
            "GetRoadmapFunction",
            "get-roadmap",
            timeout=Duration.seconds(29),
            environment=data_api_environment,
            layers=[shared_layer],
        )
        self.cluster.grant_data_api_access(get_roadmap_function)
        self.http_api.add_routes(
            path="/candidate/roadmap",
            methods=[apigwv2.HttpMethod.GET],
            integration=apigwv2_integrations.HttpLambdaIntegration(
                "GetRoadmapIntegration", get_roadmap_function
            ),
        )

        # Create a roadmap run and start generation in the background.
        start_roadmap_function = self._create_python_function(
            "StartRoadmapFunction",
            "start-roadmap",
            timeout=Duration.seconds(29),
            environment={
                **data_api_environment,
                "GUIDANCE_FUNCTION_NAME": run_guidance_agent_function.function_name,
            },
            layers=[shared_layer],
        )
        self.cluster.grant_data_api_access(start_roadmap_function)
        run_guidance_agent_function.grant_invoke(start_roadmap_function)
        self.http_api.add_routes(
            path="/candidate/roadmap",
            methods=[apigwv2.HttpMethod.POST],
            integration=apigwv2_integrations.HttpLambdaIntegration(
                "StartRoadmapIntegration", start_roadmap_function
            ),
        )

        # Mark a roadmap skill complete or undo its completion.
        set_skill_done_function = self._create_python_function(
            "SetSkillDoneFunction",
            "set-skill-done",
            timeout=Duration.seconds(29),
            environment=data_api_environment,
            layers=[shared_layer],
        )
        self.cluster.grant_data_api_access(set_skill_done_function)
        self.http_api.add_routes(
            path="/candidate/done-skills/{skill_id}",
            methods=[apigwv2.HttpMethod.PUT, apigwv2.HttpMethod.DELETE],
            integration=apigwv2_integrations.HttpLambdaIntegration(
                "SetSkillDoneIntegration", set_skill_done_function
            ),
        )

        # List the skills available in the listing editor.
        list_skills_function = self._create_python_function(
            "ListSkillsFunction",
            "list-skills",
            timeout=Duration.seconds(29),
            environment=data_api_environment,
            layers=[shared_layer],
        )
        self.cluster.grant_data_api_access(list_skills_function)
        self.http_api.add_routes(
            path="/skills",
            methods=[apigwv2.HttpMethod.GET],
            integration=apigwv2_integrations.HttpLambdaIntegration("ListSkillsIntegration", list_skills_function),
        )

        # Detect known skills in a recruiter's job description.
        detect_listing_skills_function = self._create_python_function(
            "DetectListingSkillsFunction",
            "detect-listing-skills",
            timeout=Duration.seconds(29),
            environment=data_api_environment,
            layers=[shared_layer],
        )
        self.cluster.grant_data_api_access(detect_listing_skills_function)
        self.http_api.add_routes(
            path="/recruiter/listings/detect-skills",
            methods=[apigwv2.HttpMethod.POST],
            integration=apigwv2_integrations.HttpLambdaIntegration(
                "DetectListingSkillsIntegration", detect_listing_skills_function
            ),
        )

        # Publish a new job listing with its required skills.
        create_listing_function = self._create_python_function(
            "CreateListingFunction",
            "create-listing",
            timeout=Duration.seconds(29),
            environment=data_api_environment,
            layers=[shared_layer],
        )
        self.cluster.grant_data_api_access(create_listing_function)
        self.http_api.add_routes(
            path="/recruiter/listings",
            methods=[apigwv2.HttpMethod.POST],
            integration=apigwv2_integrations.HttpLambdaIntegration(
                "CreateListingIntegration", create_listing_function
            ),
        )

        # List the signed-in recruiter's job postings.
        list_listings_function = self._create_python_function(
            "ListListingsFunction",
            "list-listings",
            timeout=Duration.seconds(29),
            environment=data_api_environment,
            layers=[shared_layer],
        )
        self.cluster.grant_data_api_access(list_listings_function)
        self.http_api.add_routes(
            path="/recruiter/listings",
            methods=[apigwv2.HttpMethod.GET],
            integration=apigwv2_integrations.HttpLambdaIntegration(
                "ListListingsIntegration", list_listings_function
            ),
        )

        # Load one of the recruiter's listings for review or editing.
        get_listing_function = self._create_python_function(
            "GetListingFunction",
            "get-listing",
            timeout=Duration.seconds(29),
            environment=data_api_environment,
            layers=[shared_layer],
        )
        self.cluster.grant_data_api_access(get_listing_function)
        self.http_api.add_routes(
            path="/recruiter/listings/{listing_id}",
            methods=[apigwv2.HttpMethod.GET],
            integration=apigwv2_integrations.HttpLambdaIntegration("GetListingIntegration", get_listing_function),
        )

        # Update a job listing and its required skills.
        update_listing_function = self._create_python_function(
            "UpdateListingFunction",
            "update-listing",
            timeout=Duration.seconds(29),
            environment=data_api_environment,
            layers=[shared_layer],
        )
        self.cluster.grant_data_api_access(update_listing_function)
        self.http_api.add_routes(
            path="/recruiter/listings/{listing_id}",
            methods=[apigwv2.HttpMethod.PUT],
            integration=apigwv2_integrations.HttpLambdaIntegration(
                "UpdateListingIntegration", update_listing_function
            ),
        )

        # Close a job listing to new applications.
        close_listing_function = self._create_python_function(
            "CloseListingFunction",
            "close-listing",
            timeout=Duration.seconds(29),
            environment=data_api_environment,
            layers=[shared_layer],
        )
        self.cluster.grant_data_api_access(close_listing_function)
        self.http_api.add_routes(
            path="/recruiter/listings/{listing_id}/close",
            methods=[apigwv2.HttpMethod.POST],
            integration=apigwv2_integrations.HttpLambdaIntegration(
                "CloseListingIntegration", close_listing_function
            ),
        )

        # List open jobs with resume match scores when available.
        list_open_listings_function = self._create_python_function(
            "ListOpenListingsFunction",
            "list-open-listings",
            timeout=Duration.seconds(29),
            environment=data_api_environment,
            layers=[shared_layer],
        )
        self.cluster.grant_data_api_access(list_open_listings_function)
        self.http_api.add_routes(
            path="/candidate/listings",
            methods=[apigwv2.HttpMethod.GET],
            integration=apigwv2_integrations.HttpLambdaIntegration(
                "ListOpenListingsIntegration", list_open_listings_function
            ),
        )

        # Show an open job with the candidate's match and application status.
        get_open_listing_function = self._create_python_function(
            "GetOpenListingFunction",
            "get-open-listing",
            timeout=Duration.seconds(29),
            environment=data_api_environment,
            layers=[shared_layer],
        )
        self.cluster.grant_data_api_access(get_open_listing_function)
        self.http_api.add_routes(
            path="/candidate/listings/{listing_id}",
            methods=[apigwv2.HttpMethod.GET],
            integration=apigwv2_integrations.HttpLambdaIntegration(
                "GetOpenListingIntegration", get_open_listing_function
            ),
        )

        # Submit an application with the latest assessed resume and start an insight run.
        apply_to_listing_function = self._create_python_function(
            "ApplyToListingFunction",
            "apply-to-listing",
            timeout=Duration.seconds(29),
            environment={
                **data_api_environment,
                "GUIDANCE_FUNCTION_NAME": run_guidance_agent_function.function_name,
            },
            layers=[shared_layer],
        )
        self.cluster.grant_data_api_access(apply_to_listing_function)
        run_guidance_agent_function.grant_invoke(apply_to_listing_function)
        self.http_api.add_routes(
            path="/candidate/listings/{listing_id}/apply",
            methods=[apigwv2.HttpMethod.POST],
            integration=apigwv2_integrations.HttpLambdaIntegration(
                "ApplyToListingIntegration", apply_to_listing_function
            ),
        )

        # List the candidate's applications and their decisions.
        list_applications_function = self._create_python_function(
            "ListApplicationsFunction",
            "list-applications",
            timeout=Duration.seconds(29),
            environment=data_api_environment,
            layers=[shared_layer],
        )
        self.cluster.grant_data_api_access(list_applications_function)
        self.http_api.add_routes(
            path="/candidate/applications",
            methods=[apigwv2.HttpMethod.GET],
            integration=apigwv2_integrations.HttpLambdaIntegration(
                "ListApplicationsIntegration", list_applications_function
            ),
        )

        # Group incoming applications by the recruiter's job listings.
        list_recruiter_applications_function = self._create_python_function(
            "ListRecruiterApplicationsFunction",
            "list-recruiter-applications",
            timeout=Duration.seconds(29),
            environment=data_api_environment,
            layers=[shared_layer],
        )
        self.cluster.grant_data_api_access(list_recruiter_applications_function)
        self.http_api.add_routes(
            path="/recruiter/applications",
            methods=[apigwv2.HttpMethod.GET],
            integration=apigwv2_integrations.HttpLambdaIntegration(
                "ListRecruiterApplicationsIntegration", list_recruiter_applications_function
            ),
        )

        # Give the recruiter a temporary link to the applicant's resume.
        get_application_resume_function = self._create_python_function(
            "GetApplicationResumeFunction",
            "get-application-resume",
            timeout=Duration.seconds(29),
            environment={**data_api_environment, "RESUME_BUCKET_NAME": self.resume_bucket.bucket_name},
            layers=[shared_layer],
        )
        self.cluster.grant_data_api_access(get_application_resume_function)
        self.resume_bucket.grant_read(get_application_resume_function, "resumes/*")
        self.http_api.add_routes(
            path="/recruiter/applications/{application_id}/resume",
            methods=[apigwv2.HttpMethod.GET],
            integration=apigwv2_integrations.HttpLambdaIntegration(
                "GetApplicationResumeIntegration", get_application_resume_function
            ),
        )

        # Compare the listing's requirements with the applicant's resume evidence.
        get_application_requirements_function = self._create_python_function(
            "GetApplicationRequirementsFunction",
            "get-application-requirements",
            timeout=Duration.seconds(29),
            environment=data_api_environment,
            layers=[shared_layer],
        )
        self.cluster.grant_data_api_access(get_application_requirements_function)
        self.http_api.add_routes(
            path="/recruiter/applications/{application_id}/requirements",
            methods=[apigwv2.HttpMethod.GET],
            integration=apigwv2_integrations.HttpLambdaIntegration(
                "GetApplicationRequirementsIntegration", get_application_requirements_function
            ),
        )

        # Suppress email addresses with bounces or complaints through SES.
        email_configuration_set = ses.ConfigurationSet(
            self,
            "EmailConfigurationSet",
            configuration_set_name=EMAIL_CONFIGURATION_SET_NAME,
            suppression_reasons=ses.SuppressionReasons.BOUNCES_AND_COMPLAINTS,
        )
        # Verify the sending domain and enable DKIM signing.
        email_identity = ses.EmailIdentity(
            self,
            "EmailIdentity",
            identity=ses.Identity.public_hosted_zone(hosted_zone),
            configuration_set=email_configuration_set,
            dkim_identity=ses.DkimIdentity.easy_dkim(ses.EasyDkimSigningKeyLength.RSA_2048_BIT),
        )
        # Publish the sending domain's DMARC policy.
        route53.TxtRecord(
            self, "DmarcRecord", zone=hosted_zone, record_name=f"_dmarc.{DOMAIN_NAME}", values=[DMARC_POLICY]
        )

        # Retain failed decision email messages for inspection.
        decision_email_dead_letter_queue = sqs.Queue(
            self,
            "DecisionEmailDeadLetterQueue",
            queue_name="kerjaready-decision-email-dlq",
            retention_period=Duration.days(14),
            encryption=sqs.QueueEncryption.SQS_MANAGED,
            enforce_ssl=True,
        )
        # Queue decision emails and move repeatedly failed messages to the dead-letter queue.
        decision_email_queue = sqs.Queue(
            self,
            "DecisionEmailQueue",
            queue_name="kerjaready-decision-email",
            visibility_timeout=Duration.minutes(6),
            encryption=sqs.QueueEncryption.SQS_MANAGED,
            enforce_ssl=True,
            dead_letter_queue=sqs.DeadLetterQueue(max_receive_count=3, queue=decision_email_dead_letter_queue),
        )

        # Send queued decision emails through SES and report failures per message.
        send_decision_email_function = self._create_python_function(
            "SendDecisionEmailFunction",
            "send-decision-email",
            timeout=Duration.minutes(1),
            environment={
                **data_api_environment,
                "SITE_URL": SITE_URL,
                "EMAIL_FROM": EMAIL_FROM,
                "EMAIL_CONFIGURATION_SET": email_configuration_set.configuration_set_name,
            },
            layers=[shared_layer],
        )
        self.cluster.grant_data_api_access(send_decision_email_function)
        send_decision_email_function.add_event_source(
            lambda_event_sources.SqsEventSource(
                decision_email_queue, batch_size=10, report_batch_item_failures=True, max_concurrency=2
            )
        )
        # Restrict the sender's SES permissions to the configured no-reply address.
        send_from_noreply = {"StringEquals": {"ses:FromAddress": EMAIL_FROM_ADDRESS}}
        send_decision_email_function.add_to_role_policy(
            iam.PolicyStatement(
                actions=["ses:SendEmail"],
                resources=[
                    email_identity.email_identity_arn,
                    self.format_arn(
                        service="ses", resource="configuration-set", resource_name=EMAIL_CONFIGURATION_SET_NAME
                    ),
                ],
                conditions=send_from_noreply,
            )
        )
        send_decision_email_function.add_to_role_policy(
            iam.PolicyStatement(
                actions=["ses:SendEmail"],
                resources=[self.format_arn(service="ses", resource="identity", resource_name="*")],
                conditions=send_from_noreply,
            )
        )

        # Record the recruiter's decision and queue a notification for the applicant.
        decide_application_function = self._create_python_function(
            "DecideApplicationFunction",
            "decide-application",
            timeout=Duration.seconds(29),
            environment={**data_api_environment, "DECISION_EMAIL_QUEUE_URL": decision_email_queue.queue_url},
            layers=[shared_layer],
        )
        self.cluster.grant_data_api_access(decide_application_function)
        decide_application_function.add_to_role_policy(
            iam.PolicyStatement(actions=["sqs:SendMessage"], resources=[decision_email_queue.queue_arn])
        )
        self.http_api.add_routes(
            path="/recruiter/applications/{application_id}/decision",
            methods=[apigwv2.HttpMethod.POST],
            integration=apigwv2_integrations.HttpLambdaIntegration(
                "DecideApplicationIntegration", decide_application_function
            ),
        )

        # Start a background applicant insight at the recruiter's request.
        start_application_insight_function = self._create_python_function(
            "StartApplicationInsightFunction",
            "start-application-insight",
            timeout=Duration.seconds(29),
            environment={
                **data_api_environment,
                "GUIDANCE_FUNCTION_NAME": run_guidance_agent_function.function_name,
            },
            layers=[shared_layer],
        )
        self.cluster.grant_data_api_access(start_application_insight_function)
        run_guidance_agent_function.grant_invoke(start_application_insight_function)
        self.http_api.add_routes(
            path="/recruiter/applications/{application_id}/insight",
            methods=[apigwv2.HttpMethod.POST],
            integration=apigwv2_integrations.HttpLambdaIntegration(
                "StartApplicationInsightIntegration", start_application_insight_function
            ),
        )

        # Apply SQL migrations through the Data API.
        run_database_migration_function = self._create_python_function(
            "RunDatabaseMigrationFunction",
            "run-database-migration",
            timeout=Duration.minutes(4),
            environment=data_api_environment,
        )
        self.cluster.grant_data_api_access(run_database_migration_function)

        # Run migrations during deployment after Aurora is provisioned.
        triggers.Trigger(
            self,
            "RunDatabaseMigrationTrigger",
            handler = run_database_migration_function,
            timeout = Duration.minutes(5),
            execute_after=[self.cluster],
        )

        # Export resource identifiers and URLs for the deployed app.
        CfnOutput(self, "ClusterArn", value=self.cluster.cluster_arn)
        CfnOutput(self, "SecretArn", value=self.cluster.secret.secret_arn)
        CfnOutput(self, "ResumeBucketName", value=self.resume_bucket.bucket_name)
        CfnOutput(self, "UserPoolId", value=self.user_pool.user_pool_id)
        CfnOutput(self, "UserPoolClientId", value=self.user_pool_client.user_pool_client_id)
        CfnOutput(self, "UserPoolDomainUrl", value=self.user_pool_domain.base_url())
        CfnOutput(self, "GoogleRedirectUrl", value=f"{self.user_pool_domain.base_url()}/oauth2/idpresponse",)
        CfnOutput(self, "ApiUrl", value=self.http_api.api_endpoint)
        CfnOutput(self, "FrontendUrl", value=frontend_url)
        CfnOutput(self, "SiteUrl", value=SITE_URL)

    def _create_python_function(
        self,
        construct_id: str,
        folder_name: str,
        timeout: Duration,
        environment: dict | None=None,
        memory_size: int=256,
        layers: list | None = None,
    ) -> _lambda.Function:
        # Package a backend handler as a Python 3.12 Lambda.
        module_name= folder_name.replace("-", "_")
        return _lambda.Function(
            self, 
            construct_id,
            function_name = f"kerjaready-{folder_name}",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler=f"{module_name}.handler",
            code=_lambda.Code.from_asset(str(FUNCTIONS_DIR / folder_name)),
            timeout=timeout,
            memory_size=memory_size,
            environment=environment or {},
            layers=layers or [],
        )