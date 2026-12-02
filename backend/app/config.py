# from pydantic_settings import BaseSettings, SettingsConfigDict

# class Settings(BaseSettings):
#     app_name: str = "OpenAuth SSO"
#     app_database_url: str
#     oidc_issuer: str
#     oidc_authorization_url: str
#     oidc_client_id: str
#     oidc_client_secret: str
#     oidc_redirect_uri: str
#     app_base_url: str = "http://localhost:8000"
#     session_secret: str
#     cookie_secure: bool = False
#     session_ttl_seconds: int = 28800
#     log_level: str = "INFO"
#     model_config = SettingsConfigDict(env_file=".env", extra="ignore")

# settings = Settings()







from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "OpenAuth SSO"
    app_database_url: str

    # Internal URL: API container uses this to reach Keycloak
    oidc_discovery_url: str

    # Public issuer: must match the ID token's "iss" claim
    oidc_issuer: str

    oidc_authorization_url: str
    oidc_client_id: str
    oidc_client_secret: str
    oidc_redirect_uri: str

    app_base_url: str = "http://localhost:8000"
    session_secret: str
    cookie_secure: bool = False
    session_ttl_seconds: int = 28800
    log_level: str = "INFO"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
