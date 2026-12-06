import aws_cdk as cdk
import pytest
from aws_cdk.assertions import Template

from stacks.kerjaready_stacks import add_kerjaready_stacks

TEST_ACCOUNT = "123456789012"


@pytest.fixture(scope="session")
def synthesised_app():
    app = cdk.App(context={"aws:cdk:bundling-stacks": []})
    stacks = add_kerjaready_stacks(app, account=TEST_ACCOUNT)
    return stacks, app.synth()


def stack_template(synthesised_app, stack_field):
    stacks, assembly = synthesised_app
    stack = getattr(stacks, stack_field)
    return Template.from_json(assembly.get_stack_by_name(stack.stack_name).template)


@pytest.fixture(scope="session")
def kerjaready_stacks(synthesised_app):
    return synthesised_app[0]


@pytest.fixture(scope="session")
def template(synthesised_app):
    return stack_template(synthesised_app, "main")


@pytest.fixture(scope="session")
def domain_template(synthesised_app):
    return stack_template(synthesised_app, "domain")


@pytest.fixture(scope="session")
def certificate_template(synthesised_app):
    return stack_template(synthesised_app, "certificate")
