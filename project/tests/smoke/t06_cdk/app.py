from aws_cdk import App, Stack, RemovalPolicy, CfnOutput
from aws_cdk import aws_s3 as s3

app = App()
stack = Stack(app, "T06CdkSmokeStack")

bucket = s3.Bucket(
    stack,
    "SmokeBucket",
    block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
    encryption=s3.BucketEncryption.S3_MANAGED,
    removal_policy=RemovalPolicy.DESTROY,
)

CfnOutput(stack, "BucketName", value=bucket.bucket_name)

app.synth()
