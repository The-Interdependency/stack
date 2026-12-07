"""Public repository status from one fixed GitHub endpoint, on operator request."""

import http.client
import json
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener


REPOSITORIES = ("stack", "a0", "skill-lib")
MAX_BYTES = 65536


class StatusError(Exception):
    """A repository lookup failed and the operator can continue using the panel."""


class RefuseRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def repository_status(repo):
    if repo not in REPOSITORIES:
        raise StatusError("Choose stack, a0 or skill-lib.")
    full_name = "The-Interdependency/" + repo
    request = Request("https://api.github.com/repos/" + full_name, headers={
        "User-Agent": "The-Interdependency-Stack-research",
        "Accept": "application/vnd.github+json",
    })
    try:
        with build_opener(RefuseRedirects()).open(request, timeout=4) as response:
            if response.status != 200:
                raise StatusError(f"GitHub returned HTTP {response.status}.")
            raw = response.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise StatusError("GitHub response exceeded 64 KiB.")
        record = json.loads(raw)
        fields = {"full_name": str, "default_branch": str, "archived": bool, "pushed_at": str}
        if (not isinstance(record, dict) or record.get("full_name") != full_name
                or not all(isinstance(record.get(k), t) for k, t in fields.items())):
            raise StatusError("Unexpected GitHub repository response.")
        return json.dumps({k: record[k] for k in fields}, ensure_ascii=True)
    except HTTPError as error:
        error.close()
        raise StatusError(f"GitHub returned HTTP {error.code}.") from error
    except (OSError, http.client.HTTPException, ValueError, RecursionError) as error:
        raise StatusError(f"GitHub lookup failed ({type(error).__name__}).") from error
