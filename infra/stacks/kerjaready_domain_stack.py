from aws_cdk import (
    CfnOutput,
    Fn,
    RemovalPolicy,
    Stack,
    aws_route53 as route53,
)
from constructs import Construct

DOMAIN_NAME = "kerjaready.me"
WWW_DOMAIN_NAME = f"www.{DOMAIN_NAME}"


class KerjaReadyDomainStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        self.hosted_zone = route53.PublicHostedZone(self, "HostedZone", zone_name=DOMAIN_NAME)
        self.hosted_zone.apply_removal_policy(RemovalPolicy.RETAIN)

        CfnOutput(self, "NameServers", value=Fn.join(", ", self.hosted_zone.hosted_zone_name_servers))
