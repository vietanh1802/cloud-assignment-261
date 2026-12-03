"""Một HTTP API cho cả ba stage, route theo routes.py."""

from aws_cdk import CfnOutput, Stack
from aws_cdk import aws_apigatewayv2 as apigw
from aws_cdk.aws_apigatewayv2_integrations import HttpLambdaIntegration

from routes import ROUTES


class ApiStack(Stack):
    def __init__(self, scope, construct_id, *, functions, web_url, **kwargs):
        super().__init__(scope, construct_id, **kwargs)
        self.api = apigw.HttpApi(
            self, "Api", api_name="project-api",
            cors_preflight=apigw.CorsPreflightOptions(
                allow_origins=[web_url], allow_headers=["content-type", "authorization"],
                allow_methods=[apigw.CorsHttpMethod.ANY]))
        integrations = {}
        for method, path, name in ROUTES:
            if name not in integrations:
                integrations[name] = HttpLambdaIntegration(name, functions[name])
            self.api.add_routes(path=path, methods=[apigw.HttpMethod(method)], integration=integrations[name])
        CfnOutput(self, "ApiUrl", value=self.api.url)
