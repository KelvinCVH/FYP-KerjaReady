import aws_cdk as cdk
import pytest
from aws_cdk.assertions import Template

from stacks.kerjaready_stack import KerjaReadyStack

LISTING_FUNCTIONS = {
    "GET /skills": "kerjaready-list-skills",
    "POST /recruiter/listings/detect-skills": "kerjaready-detect-listing-skills",
    "POST /recruiter/listings": "kerjaready-create-listing",
}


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


@pytest.mark.parametrize("function_name", LISTING_FUNCTIONS.values())
def test_each_listing_function_has_the_shared_layer_and_a_29_second_timeout(template, function_name):
    function = functions_by_name(template)[function_name]
    assert function["Timeout"] == 29
    assert function["Runtime"] == "python3.12"
    layer_refs = [layer["Ref"] for layer in function["Layers"]]
    assert any(ref.startswith("SharedCodeLayer") for ref in layer_refs)
    assert set(function["Environment"]["Variables"]) >= {"CLUSTER_ARN", "SECRET_ARN", "DATABASE_NAME"}
