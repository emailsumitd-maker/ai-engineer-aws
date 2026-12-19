"""What every framework does with your function: read its name, hints and docstring, and build the
tool description the model sees. Runs offline. Keep your logic in plain functions like this one."""
import inspect
import json
from typing import get_type_hints

KEV = {"CVE-2099-0001": "listed", "CVE-2099-0002": "not listed"}


# [snip:plain]
def kev_status(cve_id: str, strict: bool = False) -> str:
    """Say whether a CVE id is in the CISA Known Exploited Vulnerabilities list.

    Args:
        cve_id: the id, for example CVE-2099-0001.
        strict: when true, an unknown id raises an error instead of returning 'unknown'.
    """
    if cve_id in KEV:
        return KEV[cve_id]
    if strict:
        raise KeyError(cve_id)
    return "unknown"
# [/snip]


# [snip:schema]
JSON_TYPES = {str: "string", int: "integer", float: "number", bool: "boolean"}


def tool_description(fn) -> dict:
    """Build what the model is shown: a name, a description and a typed argument schema."""
    hints = get_type_hints(fn)
    hints.pop("return", None)
    params = inspect.signature(fn).parameters
    doc = inspect.getdoc(fn).split("\n\n")[0]
    return {"name": fn.__name__, "description": doc,
            "input_schema": {"type": "object",
                             "properties": {n: {"type": JSON_TYPES[t]} for n, t in hints.items()},
                             "required": [n for n, p in params.items()
                                          if p.default is inspect.Parameter.empty]}}
# [/snip]


# [snip:call]
def run_tool_call(fn, arguments: dict) -> str:
    """What the loop does when the model asks for a tool: check, call, report errors."""
    schema = tool_description(fn)["input_schema"]
    missing = [k for k in schema["required"] if k not in arguments]
    unknown = [k for k in arguments if k not in schema["properties"]]
    if missing or unknown:
        return f"error: missing {missing}, unexpected {unknown}"
    try:
        return str(fn(**arguments))
    except Exception as exc:                       # shown to the model so it can try again
        return f"error: {type(exc).__name__}: {exc}"
# [/snip]


if __name__ == "__main__":
    print(json.dumps(tool_description(kev_status), indent=2))
    print()
    for args in ({"cve_id": "CVE-2099-0001"}, {"cve_id": "CVE-2099-9999"},
                 {"cve_id": "CVE-2099-9999", "strict": True}, {"id": "CVE-2099-0001"}):
        print(f"{json.dumps(args):45} -> {run_tool_call(kev_status, args)}")
