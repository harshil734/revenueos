"""Optional check against Microsoft's published report schemas. Requires network access."""

import json
from functools import cache
from zipfile import ZipFile

import requests
from jsonschema import Draft7Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT7


@cache
def fetch(uri):
    if not uri.startswith("https://developer.microsoft.com/json-schemas/"):
        raise ValueError(uri)
    r = requests.get(uri, timeout=20)
    r.raise_for_status()
    return Resource.from_contents(r.json(), default_specification=DRAFT7)


registry = Registry(retrieve=fetch)
with ZipFile("docs/RevenueOS-PowerBI.zip") as z:
    for path in z.namelist():
        data = json.loads(z.read(path))
        if "$schema" in data:
            schema = fetch(data["$schema"]).contents
            Draft7Validator(schema, registry=registry).validate(data)
            print("Validated", path)
