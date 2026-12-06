import json

import aws_cdk as cdk
import pytest
from aws_cdk.assertions import Template

from stacks.kerjaready_stack import KerjaReadyStack

LISTING_FUNCTIONS = {
    "GET /skills": "kerjaready-list-skills",
    "POST /recruiter/listings/detect-skills": "kerjaready-detect-listing-skills",
    "POST /recruiter/listings": "kerjaready-create-listing",
    "GET /recruiter/listings": "kerjaready-list-listings",
    "GET /recruiter/listings/{listing_id}": "kerjaready-get-listing",
    "PUT /recruiter/listings/{listing_id}": "kerjaready-update-listing",
    "POST /recruiter/listings/{listing_id}/close": "kerjaready-close-listing",
    "GET /candidate/listings": "kerjaready-list-open-listings",
    "GET /candidate/listings/{listing_id}": "kerjaready-get-open-listing",
    "POST /candidate/listings/{listing_id}/apply": "kerjaready-apply-to-listing",
    "GET /candidate/applications": "kerjaready-list-applications",
    "GET /recruiter/applications": "kerjaready-list-recruiter-applications",
    "GET /recruiter/applications/{application_id}/resume": "kerjaready-get-application-resume",
    "GET /recruiter/applications/{application_id}/requirements": "kerjaready-get-application-requirements",
    "POST /recruiter/applications/{application_id}/decision": "kerjaready-decide-application",
    "POST /recruiter/applications/{application_id}/insight": "kerjaready-start-application-insight",
}
APPLICATION_FUNCTIONS = (
    "kerjaready-list-recruiter-applications",
    "kerjaready-get-application-resume",
    "kerjaready-get-application-requirements",
    "kerjaready-decide-application",
    "kerjaready-start-application-insight",
)


@pytest.fixture(scope="module")
def template():
    app = cdk.App(context={"aws:cdk:bundling-stacks": []})
    stack = KerjaReadyStack(app, "TestStack", env=cdk.Environment(account="123456789012", region="ap-southeast-5"))
    return Template.from_stack(stack)


def functions_by_name(template):
    functions = template.find_resources("AWS::Lambda::Function")
    return {props["Properties"].get("FunctionName"): props["Properties"] for props in functions.values()}


@pytest.mark.parametrize("route_key", LISTING_FUNCTIONS)
def test_each_listing_route_exists_and_requires_sign_in(template, route_key):
    routes = template.find_resources("AWS::ApiGatewayV2::Route", {"Properties": {"RouteKey": route_key}})
    assert len(routes) == 1, f"{route_key} is missing"
    [route] = routes.values()
    assert route["Properties"]["AuthorizationType"] == "JWT"


@pytest.mark.parametrize(("route_key", "function_name"), LISTING_FUNCTIONS.items())
def test_each_listing_route_calls_its_own_function(template, route_key, function_name):
    [route] = template.find_resources("AWS::ApiGatewayV2::Route", {"Properties": {"RouteKey": route_key}}).values()
    integration_id = route["Properties"]["Target"]["Fn::Join"][1][1]["Ref"]
    integration = template.find_resources("AWS::ApiGatewayV2::Integration")[integration_id]
    function_id = integration["Properties"]["IntegrationUri"]["Fn::GetAtt"][0]
    function = template.find_resources("AWS::Lambda::Function")[function_id]
    assert function["Properties"]["FunctionName"] == function_name


@pytest.mark.parametrize("function_name", LISTING_FUNCTIONS.values())
def test_each_listing_function_has_the_shared_layer_and_a_29_second_timeout(template, function_name):
    function = functions_by_name(template)[function_name]
    assert function["Timeout"] == 29
    assert function["Runtime"] == "python3.12"
    layer_refs = [layer["Ref"] for layer in function["Layers"]]
    assert any(ref.startswith("SharedCodeLayer") for ref in layer_refs)
    assert set(function["Environment"]["Variables"]) >= {"CLUSTER_ARN", "SECRET_ARN", "DATABASE_NAME"}


def s3_statements(template, function_name):
    role_id = functions_by_name(template)[function_name]["Role"]["Fn::GetAtt"][0]
    statements = []
    for policy in template.find_resources("AWS::IAM::Policy").values():
        if {"Ref": role_id} not in policy["Properties"]["Roles"]:
            continue
        for statement in policy["Properties"]["PolicyDocument"]["Statement"]:
            actions = statement["Action"] if isinstance(statement["Action"], list) else [statement["Action"]]
            if any(action.startswith("s3:") for action in actions):
                statements.append((actions, json.dumps(statement["Resource"])))
    return statements


def test_only_the_resume_link_function_can_read_resumes_and_none_can_write(template):
    for function_name in APPLICATION_FUNCTIONS:
        actions = {action for found, _ in s3_statements(template, function_name) for action in found}
        assert not any(action.startswith(("s3:PutObject", "s3:DeleteObject", "s3:Abort")) for action in actions)
        if function_name == "kerjaready-get-application-resume":
            assert "s3:GetObject*" in actions
        else:
            assert actions == set()


def test_the_resume_link_function_reads_only_the_resumes_folder_of_the_resume_bucket(template):
    [(actions, resources)] = [
        found for found in s3_statements(template, "kerjaready-get-application-resume") if "s3:GetObject*" in found[0]
    ]
    assert "ResumeBucket" in resources and "/resumes/*" in resources


def test_only_the_resume_link_function_knows_the_resume_bucket(template):
    functions = functions_by_name(template)
    for function_name in APPLICATION_FUNCTIONS:
        variables = functions[function_name]["Environment"]["Variables"]
        assert ("RESUME_BUCKET_NAME" in variables) is (function_name == "kerjaready-get-application-resume")
