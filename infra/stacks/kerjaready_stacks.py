from typing import NamedTuple

import aws_cdk as cdk

from stacks.kerjaready_certificate_stack import KerjaReadyCertificateStack
from stacks.kerjaready_ci_stack import KerjaReadyCiStack
from stacks.kerjaready_domain_stack import KerjaReadyDomainStack
from stacks.kerjaready_stack import KerjaReadyStack

APP_REGION = "ap-southeast-5"
CLOUDFRONT_CERTIFICATE_REGION = "us-east-1"


class KerjaReadyStacks(NamedTuple):
    domain: KerjaReadyDomainStack
    certificate: KerjaReadyCertificateStack
    main: KerjaReadyStack
    ci: KerjaReadyCiStack


def add_kerjaready_stacks(app: cdk.App, account: str) -> KerjaReadyStacks:
    app_env = cdk.Environment(account=account, region=APP_REGION)
    certificate_env = cdk.Environment(account=account, region=CLOUDFRONT_CERTIFICATE_REGION)

    domain = KerjaReadyDomainStack(app, "KerjaReadyDomainStack", env=certificate_env, cross_region_references=True)
    certificate = KerjaReadyCertificateStack(
        app,
        "KerjaReadyCertificateStack",
        hosted_zone=domain.hosted_zone,
        env=certificate_env,
        cross_region_references=True,
    )
    main = KerjaReadyStack(
        app,
        "KerjaReadyStack",
        hosted_zone=domain.hosted_zone,
        certificate=certificate.certificate,
        env=app_env,
        cross_region_references=True,
    )
    ci = KerjaReadyCiStack(app, "KerjaReadyCiStack", env=app_env)
    return KerjaReadyStacks(domain, certificate, main, ci)
