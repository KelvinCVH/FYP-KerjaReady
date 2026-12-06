import pytest

from stacks.kerjaready_domain_stack import DOMAIN_NAME, WWW_DOMAIN_NAME

SITE_URL = "https://kerjaready.me"
LOCALHOST = "http://localhost:5173"
CLOUDFRONT_HOSTED_ZONE_ID = "Z2FDTNDATAQYW2"
RECORDS = [(name, record_type) for name in (DOMAIN_NAME, WWW_DOMAIN_NAME) for record_type in ("A", "AAAA")]


def only(template, resource_type):
    [(logical_id, resource)] = template.find_resources(resource_type).items()
    return logical_id, resource


def distribution_config(template):
    return only(template, "AWS::CloudFront::Distribution")[1]["Properties"]["DistributionConfig"]


def cloudfront_url(template, path=""):
    distribution_id, _ = only(template, "AWS::CloudFront::Distribution")
    parts = ["https://", {"Fn::GetAtt": [distribution_id, "DomainName"]}]
    return {"Fn::Join": ["", [*parts, path] if path else parts]}


def is_cross_region_import(value, producer):
    reader_id, export_name = value["Fn::GetAtt"]
    return reader_id.startswith("ExportsReader") and export_name.startswith(
        f"/cdk/exports/KerjaReadyStack/{producer}useast1Ref"
    )


def test_the_domain_and_certificate_stacks_are_in_us_east_1_and_the_app_in_ap_southeast_5(kerjaready_stacks):
    assert (kerjaready_stacks.domain.region, kerjaready_stacks.certificate.region) == ("us-east-1", "us-east-1")
    assert (kerjaready_stacks.main.region, kerjaready_stacks.ci.region) == ("ap-southeast-5", "ap-southeast-5")


def test_deploying_the_app_stack_deploys_the_certificate_and_domain_stacks_first(kerjaready_stacks):
    def names(stack):
        return {dependency.stack_name for dependency in stack.dependencies}

    assert names(kerjaready_stacks.main) == {"KerjaReadyDomainStack", "KerjaReadyCertificateStack"}
    assert names(kerjaready_stacks.certificate) == {"KerjaReadyDomainStack"}
    assert names(kerjaready_stacks.domain) == set()


def test_the_hosted_zone_is_kerjaready_me_and_is_kept_when_its_stack_is_deleted(domain_template):
    _, zone = only(domain_template, "AWS::Route53::HostedZone")
    assert zone["Properties"] == {"Name": "kerjaready.me."}
    assert (zone["DeletionPolicy"], zone["UpdateReplacePolicy"]) == ("Retain", "Retain")


def test_the_domain_stack_outputs_the_name_servers(domain_template):
    zone_id, _ = only(domain_template, "AWS::Route53::HostedZone")
    assert domain_template.to_json()["Outputs"]["NameServers"]["Value"] == {
        "Fn::Join": [", ", {"Fn::GetAtt": [zone_id, "NameServers"]}]
    }


def test_the_certificate_covers_both_names_and_is_validated_through_dns_in_the_zone(
    domain_template, certificate_template
):
    zone_id, _ = only(domain_template, "AWS::Route53::HostedZone")
    [zone_export] = [
        output["Export"]["Name"]
        for output in domain_template.to_json()["Outputs"].values()
        if output["Value"] == {"Ref": zone_id} and "Export" in output
    ]
    _, certificate = only(certificate_template, "AWS::CertificateManager::Certificate")
    properties = certificate["Properties"]

    assert properties["DomainName"] == "kerjaready.me"
    assert properties["SubjectAlternativeNames"] == ["www.kerjaready.me"]
    assert properties["ValidationMethod"] == "DNS"
    assert properties["DomainValidationOptions"] == [
        {"DomainName": name, "HostedZoneId": {"Fn::ImportValue": zone_export}}
        for name in ("kerjaready.me", "www.kerjaready.me")
    ]


def test_the_distribution_serves_both_names_with_the_us_east_1_certificate(template):
    config = distribution_config(template)
    certificate = config["ViewerCertificate"]

    assert config["Aliases"] == ["kerjaready.me", "www.kerjaready.me"]
    assert is_cross_region_import(certificate["AcmCertificateArn"], "KerjaReadyCertificateStack")
    assert (certificate["SslSupportMethod"], certificate["MinimumProtocolVersion"]) == ("sni-only", "TLSv1.2_2021")
    assert config["DefaultCacheBehavior"]["ViewerProtocolPolicy"] == "redirect-to-https"


def test_every_viewer_request_goes_through_the_www_redirect_function(template):
    function_id, function = only(template, "AWS::CloudFront::Function")
    config = distribution_config(template)

    assert function["Properties"]["Name"] == "kerjaready-redirect-www"
    assert function["Properties"]["FunctionConfig"]["Runtime"] == "cloudfront-js-2.0"
    assert function["Properties"]["AutoPublish"] is True
    assert config["DefaultCacheBehavior"]["FunctionAssociations"] == [
        {"EventType": "viewer-request", "FunctionARN": {"Fn::GetAtt": [function_id, "FunctionARN"]}}
    ]
    assert "CacheBehaviors" not in config


def test_the_only_a_and_aaaa_records_are_one_of_each_for_both_names(template):
    records = template.find_resources("AWS::Route53::RecordSet").values()
    assert sorted(
        (record["Properties"]["Name"], record["Properties"]["Type"])
        for record in records
        if record["Properties"]["Type"] in ("A", "AAAA")
    ) == sorted((f"{name}.", record_type) for name, record_type in RECORDS)


@pytest.mark.parametrize(("name", "record_type"), RECORDS)
def test_each_record_is_an_alias_to_the_distribution_in_the_zone(template, name, record_type):
    distribution_id, _ = only(template, "AWS::CloudFront::Distribution")
    [record] = template.find_resources(
        "AWS::Route53::RecordSet", {"Properties": {"Name": f"{name}.", "Type": record_type}}
    ).values()
    alias = record["Properties"]["AliasTarget"]
    map_name, _, _ = alias["HostedZoneId"]["Fn::FindInMap"]

    assert alias["DNSName"] == {"Fn::GetAtt": [distribution_id, "DomainName"]}
    assert template.to_json()["Mappings"][map_name]["aws"]["zoneId"] == CLOUDFRONT_HOSTED_ZONE_ID
    assert is_cross_region_import(record["Properties"]["HostedZoneId"], "KerjaReadyDomainStack")


def callback_urls(template):
    return only(template, "AWS::Cognito::UserPoolClient")[1]["Properties"]["CallbackURLs"]


def logout_urls(template):
    return only(template, "AWS::Cognito::UserPoolClient")[1]["Properties"]["LogoutURLs"]


def api_cors_origins(template):
    return only(template, "AWS::ApiGatewayV2::Api")[1]["Properties"]["CorsConfiguration"]["AllowOrigins"]


def resume_upload_cors_origins(template):
    [bucket] = [
        bucket
        for bucket in template.find_resources("AWS::S3::Bucket").values()
        if "CorsConfiguration" in bucket["Properties"]
    ]
    [rule] = bucket["Properties"]["CorsConfiguration"]["CorsRules"]
    return rule["AllowedOrigins"]


@pytest.mark.parametrize(
    ("urls_of", "path"),
    [
        (callback_urls, "/auth/callback"),
        (logout_urls, "/sign-in"),
        (api_cors_origins, ""),
        (resume_upload_cors_origins, ""),
    ],
)
def test_the_site_is_allowed_beside_localhost_and_the_cloudfront_url(template, urls_of, path):
    assert urls_of(template) == [f"{LOCALHOST}{path}", f"{SITE_URL}{path}", cloudfront_url(template, path)]


def test_the_app_stack_outputs_the_site_url_and_still_the_cloudfront_url(template):
    outputs = template.to_json()["Outputs"]
    assert outputs["SiteUrl"]["Value"] == SITE_URL
    assert outputs["FrontendUrl"]["Value"] == cloudfront_url(template)
