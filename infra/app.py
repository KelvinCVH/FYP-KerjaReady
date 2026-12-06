import aws_cdk as cdk
from stacks.kerjaready_stacks import add_kerjaready_stacks

app = cdk.App()

add_kerjaready_stacks(app, account="063103766930")

app.synth()
