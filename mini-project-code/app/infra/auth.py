"""Cognito: user pool (self-signup disabled), Hosted UI, pre-created demo accounts. Includes secret key for test routes."""

from aws_cdk import CfnOutput, RemovalPolicy, Stack
from aws_cdk import aws_cognito as cognito
from aws_cdk import aws_secretsmanager as sm
from aws_cdk import custom_resources as cr

# Demo accounts (fixed passwords, documented in README). admin belongs to the "admin" group.
USERS = {"sv001": "Demo@2026", "sv002": "Demo@2026", "sv003": "Demo@2026", "admin": "Admin@2026"}


class AuthStack(Stack):
    def __init__(self, scope, construct_id, *, web_url, **kwargs):
        super().__init__(scope, construct_id, **kwargs)
        self.pool = cognito.UserPool(
            self, "Users", user_pool_name="project-users", self_sign_up_enabled=False,
            sign_in_aliases=cognito.SignInAliases(username=True), removal_policy=RemovalPolicy.DESTROY)
        domain = self.pool.add_domain("Domain", cognito_domain=cognito.CognitoDomainOptions(
            domain_prefix=f"project-261-{self.account}"))
        self.client = self.pool.add_client(
            "Web", user_pool_client_name="project-web", generate_secret=False,
            auth_flows=cognito.AuthFlow(user_password=True),  # allows AWS tests to obtain tokens with password
            o_auth=cognito.OAuthSettings(
                flows=cognito.OAuthFlows(implicit_code_grant=True), scopes=[cognito.OAuthScope.OPENID],
                callback_urls=[web_url + "/"], logout_urls=[web_url + "/"]),
            supported_identity_providers=[cognito.UserPoolClientIdentityProvider.COGNITO])
        self.domain = domain.base_url()

        group = cognito.CfnUserPoolGroup(self, "AdminGroup", user_pool_id=self.pool.user_pool_id, group_name="admin")
        for name, password in USERS.items():
            user = cognito.CfnUserPoolUser(self, f"User-{name}", user_pool_id=self.pool.user_pool_id,
                                           username=name, message_action="SUPPRESS")
            # Set a permanent password so users can sign in immediately without a forced password change.
            set_password = cr.AwsCustomResource(
                self, f"Password-{name}", install_latest_aws_sdk=False,
                on_update=cr.AwsSdkCall(
                    service="CognitoIdentityServiceProvider", action="adminSetUserPassword",
                    parameters={"UserPoolId": self.pool.user_pool_id, "Username": name,
                                "Password": password, "Permanent": True},
                    physical_resource_id=cr.PhysicalResourceId.of(f"password-{name}")),
                policy=cr.AwsCustomResourcePolicy.from_sdk_calls(resources=[self.pool.user_pool_arn]))
            set_password.node.add_dependency(user)
            if name == "admin":
                cognito.CfnUserPoolUserToGroupAttachment(
                    self, "AdminInGroup", user_pool_id=self.pool.user_pool_id,
                    group_name=group.ref, username=name).node.add_dependency(user)

        # Secret key for /test/... routes: generated on deploy, passed to Lambdas via TEST_KEY env var.
        # Do not use a fixed name: deleted secrets stay reserved for several days, causing name collisions on redeploy.
        self.test_key_secret = sm.Secret(
            self, "TestKey", removal_policy=RemovalPolicy.DESTROY,
            generate_secret_string=sm.SecretStringGenerator(exclude_punctuation=True, password_length=32))
        self.test_key = self.test_key_secret.secret_value.unsafe_unwrap()

        CfnOutput(self, "UserPoolId", value=self.pool.user_pool_id)
        CfnOutput(self, "ClientId", value=self.client.user_pool_client_id)
        CfnOutput(self, "LoginUrl", value=self.domain)
        CfnOutput(self, "TestKeyCommand", value=f"aws secretsmanager get-secret-value --secret-id "
                                                f"{self.test_key_secret.secret_arn} --query SecretString --output text")
