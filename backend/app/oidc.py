# from authlib.integrations.starlette_client import OAuth
# from app.config import settings

# oauth = OAuth()
# oauth.register(
#     name="keycloak",
#     server_metadata_url=f"{settings.oidc_issuer}/.well-known/openid-configuration",
#     authorize_url=settings.oidc_authorization_url,
#     client_id=settings.oidc_client_id,
#     client_secret=settings.oidc_client_secret,
#     client_kwargs={"scope": "openid profile email"},
# )


from authlib.integrations.starlette_client import OAuth
from app.config import settings

oauth = OAuth()

oauth.register(
    name="keycloak",
    server_metadata_url=(
        f"{settings.oidc_discovery_url}/.well-known/openid-configuration"
    ),
    authorize_url=settings.oidc_authorization_url,
    client_id=settings.oidc_client_id,
    client_secret=settings.oidc_client_secret,
    client_kwargs={
        "scope": "openid profile email",
        "timeout": 30.0,
    },
)







# from authlib.integrations.starlette_client import OAuth
# from app.config import settings

# oauth = OAuth()

# oauth.register(
#     name="keycloak",
#     server_metadata_url=(
#         f"{settings.oidc_discovery_url}/.well-known/openid-configuration"
#     ),
#     authorize_url=settings.oidc_authorization_url,
#     client_id=settings.oidc_client_id,
#     client_secret=settings.oidc_client_secret,
#     client_kwargs={"scope": "openid profile email"},
# )
