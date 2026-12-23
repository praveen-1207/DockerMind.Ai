"""Static gates for configuration text before release, never a runtime guarantee."""
import re
import yaml

from backend.app.services.confidentiality import has_secret


def validate_output(dockerfile: str, ignore: str, compose: str | None) -> None:
    text = "\n".join([dockerfile, ignore, compose or ""])
    if (has_secret(text) or len(text) > 65536 or "\x00" in text
            or re.search(r"docker\.sock|--privileged|--security=insecure|--network=host|--mount=type=bind", text, re.I)):
        raise ValueError("Unsupported configuration")
    if not {"**/.env*", "**/*.key", "**/.docker", ".git"} <= set(ignore.splitlines()):
        raise ValueError("Incomplete exclusions")
    if not re.search(r"^FROM \S+", dockerfile, re.M) or not re.search(r"^CMD \[", dockerfile, re.M):
        raise ValueError("Missing template fields")
    if compose is None:
        return
    try:
        document = yaml.safe_load(compose)
        services = document["services"]
        if set(document) != {"services"} or len(services) != 1:
            raise ValueError()
        service = next(iter(services.values()))
        if (set(service) - {"build", "container_name", "restart", "ports", "deploy"}
                or service["build"] != {"context": ".", "dockerfile": "Dockerfile"}
                or len(service["ports"]) != 1
                or not re.fullmatch(r"127\.0\.0\.1:\d{1,5}:\d{1,5}", service["ports"][0])):
            raise ValueError()
    except (yaml.YAMLError, TypeError, KeyError, IndexError, AttributeError, ValueError):
        raise ValueError("Invalid generated Compose") from None
