from aws_cdk import (
    Stack,
    aws_certificatemanager as acm,
    aws_route53 as route53,
)
from constructs import Construct

from stacks.kerjaready_domain_stack import DOMAIN_NAME, WWW_DOMAIN_NAME


class KerjaReadyCertificateStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, *, hosted_zone: route53.IHostedZone, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        self.certificate = acm.Certificate(
            self,
            "Certificate",
            certificate_name="kerjaready-web-app",
            domain_name=DOMAIN_NAME,
            subject_alternative_names=[WWW_DOMAIN_NAME],
            validation=acm.CertificateValidation.from_dns(hosted_zone),
        )
