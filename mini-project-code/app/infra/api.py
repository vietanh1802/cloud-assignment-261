"""Single HTTP API for all three stages, routed according to routes.py. Routes requiring login attach a JWT authorizer (Cognito)."""

from aws_cdk import CfnOutput, Stack
from aws_cdk import aws_apigatewayv2 as apigw
from aws_cdk.aws_apigatewayv2_authorizers import HttpJwtAuthorizer
from aws_cdk.aws_apigatewayv2_integrations import HttpLambdaIntegration

from routes import ROUTES, needs_login


class ApiStack(Stack):
    def __init__(self, scope, construct_id, *, functions, web_url, auth, **kwargs):
        super().__init__(scope, construct_id, **kwargs)
        self.api = apigw.HttpApi(
            self, "Api", api_name="project-api",
            cors_preflight=apigw.CorsPreflightOptions(
                allow_origins=[web_url], allow_headers=["content-type", "authorization", "x-test-key"],
                allow_methods=[apigw.CorsHttpMethod.ANY]))
        jwt = HttpJwtAuthorizer(
            "Cognito", f"https://cognito-idp.{self.region}.amazonaws.com/{auth.pool.user_pool_id}",
            jwt_audience=[auth.client.user_pool_client_id])
        integrations = {}
        for method, path, name in ROUTES:
            if name not in integrations:
                integrations[name] = HttpLambdaIntegration(name, functions[name])
            self.api.add_routes(path=path, methods=[apigw.HttpMethod(method)], integration=integrations[name],
                                authorizer=jwt if needs_login(path) else None)
        CfnOutput(self, "ApiUrl", value=self.api.url)
