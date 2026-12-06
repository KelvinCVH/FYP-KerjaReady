import aws_cdk as cdk
import pytest
from aws_cdk.assertions import Template

from stacks.kerjaready_stack import KerjaReadyStack

GUIDANCE_FUNCTION = "kerjaready-run-guidance-agent"
INVOKERS = (
    "kerjaready-start-roadmap",
    "kerjaready-apply-to-listing",
    "kerjaready-start-application-insight",
)


@pytest.fixture(scope="module")
def template():
    app = cdk.App(context={"aws:cdk:bundling-stacks": []})
    stack = KerjaReadyStack(app, "TestStack", env=cdk.Environment(account="123456789012", region="ap-southeast-5"))
    return Template.from_stack(stack)


def function_ids(template):
    return {
        props["Properties"].get("FunctionName"): logical_id
        for logical_id, props in template.find_resources("AWS::Lambda::Function").items()
    }


def invoke_statements(template, role_id):
    found = []
    for policy in template.find_resources("AWS::IAM::Policy").values():
        if {"Ref": role_id} not in policy["Properties"]["Roles"]:
            continue
        for statement in policy["Properties"]["PolicyDocument"]["Statement"]:
            actions = statement["Action"] if isinstance(statement["Action"], list) else [statement["Action"]]
            if any(action.startswith("lambda:Invoke") for action in actions):
                found.append(statement)
    return found


def invokes_only(statement, guidance_id):
    resources = statement["Resource"] if isinstance(statement["Resource"], list) else [statement["Resource"]]
    return resources and all(guidance_id in str(resource) for resource in resources)


def test_only_the_three_starters_can_invoke_the_guidance_agent(template):
    ids = function_ids(template)
    guidance_id = ids[GUIDANCE_FUNCTION]
    can_invoke = set()
    for name, logical_id in ids.items():
        function = template.find_resources("AWS::Lambda::Function")[logical_id]
        role_id = function["Properties"]["Role"]["Fn::GetAtt"][0]
        if any(guidance_id in str(statement["Resource"]) for statement in invoke_statements(template, role_id)):
            can_invoke.add(name)
    assert can_invoke == set(INVOKERS)


@pytest.mark.parametrize("function_name", INVOKERS)
def test_each_starter_invokes_only_the_guidance_agent_by_its_name(template, function_name):
    ids = function_ids(template)
    function = template.find_resources("AWS::Lambda::Function")[ids[function_name]]
    role_id = function["Properties"]["Role"]["Fn::GetAtt"][0]
    statements = invoke_statements(template, role_id)

    assert statements and all(invokes_only(statement, ids[GUIDANCE_FUNCTION]) for statement in statements)
    assert function["Properties"]["Environment"]["Variables"]["GUIDANCE_FUNCTION_NAME"] == {
        "Ref": ids[GUIDANCE_FUNCTION]
    }


def test_the_guidance_agent_never_retries_a_run(template):
    configs = template.find_resources("AWS::Lambda::EventInvokeConfig")
    [config] = [item for item in configs.values() if item["Properties"]["FunctionName"] == {
        "Ref": function_ids(template)[GUIDANCE_FUNCTION]
    }]
    assert config["Properties"]["MaximumRetryAttempts"] == 0
