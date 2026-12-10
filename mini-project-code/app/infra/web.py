"""Static web hosting: private S3 bucket + CloudFront (HTTPS). Web assets and config.js are uploaded via BucketDeployment."""

from pathlib import Path

from aws_cdk import CfnOutput, RemovalPolicy, Stack
from aws_cdk import aws_cloudfront as cloudfront
from aws_cdk import aws_cloudfront_origins as origins
from aws_cdk import aws_s3 as s3
from aws_cdk import aws_s3_deployment as s3deploy

WEB = str(Path(__file__).resolve().parents[1] / "web")


class WebStack(Stack):
    def __init__(self, scope, construct_id, **kwargs):
        super().__init__(scope, construct_id, **kwargs)
        self.bucket = s3.Bucket(self, "Bucket", removal_policy=RemovalPolicy.DESTROY, auto_delete_objects=True)
        self.distribution = cloudfront.Distribution(
            self, "Cdn", default_root_object="index.html",
            default_behavior=cloudfront.BehaviorOptions(
                origin=origins.S3BucketOrigin.with_origin_access_control(self.bucket),
                viewer_protocol_policy=cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS))
        self.url = f"https://{self.distribution.distribution_domain_name}"
        CfnOutput(self, "WebUrl", value=self.url)


class WebFilesStack(Stack):
    """Separated from WebStack because it needs ApiUrl and Cognito, while API and Cognito depend on the CloudFront domain."""

    def __init__(self, scope, construct_id, *, web, api_url, auth, **kwargs):
        super().__init__(scope, construct_id, **kwargs)
        config = (f'window.API_URL = "{api_url}";\n'
                  f'window.COGNITO = {{ domain: "{auth.domain}", clientId: "{auth.client.user_pool_client_id}" }};\n')
        s3deploy.BucketDeployment(
            self, "Files", destination_bucket=web.bucket, distribution=web.distribution, distribution_paths=["/*"],
            sources=[s3deploy.Source.asset(WEB, exclude=["config.js"]), s3deploy.Source.data("config.js", config)])
