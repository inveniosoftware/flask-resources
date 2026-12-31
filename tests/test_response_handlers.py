# SPDX-FileCopyrightText: 2020-2021 CERN.
# SPDX-FileCopyrightText: 2020-2021 Northwestern University.
# SPDX-License-Identifier: MIT

"""Resources test module."""

import marshmallow as ma
import pytest

from flask_resources import (
    JSONSerializer,
    MarshmallowSerializer,
    Resource,
    ResourceConfig,
    ResponseHandler,
    response_handler,
    route,
)


@pytest.fixture(scope="module")
def resource():
    class TestSchema(ma.Schema):
        id = ma.fields.String()

    def my_headers(obj_or_list, code, many=False):
        return {"etag": "test", "content-type": "application/json"}

    class TestConfig(ResourceConfig):
        blueprint_name = "test"

        response_handlers = {
            "application/json": ResponseHandler(
                MarshmallowSerializer(
                    format_serializer_cls=JSONSerializer, object_schema_cls=TestSchema
                ),
                headers=my_headers,
            ),
            "application/vnd.test+json": ResponseHandler(
                MarshmallowSerializer(
                    format_serializer_cls=JSONSerializer, object_schema_cls=TestSchema
                ),
            ),
        }

    class TestResource(Resource):
        @response_handler()
        def one(self):
            return {"id": "one"}, 200

        @response_handler(many=True)
        def many(self):
            return [{"id": "many"}], 201

        @response_handler()
        def item(self):
            return {"id": "item"}

        @response_handler(many=True)
        def empty(self):
            return []

        @response_handler(many=True)
        def singleton(self):
            return ([{"id": "single"}],)

        def create_url_rules(self):
            return [
                route("GET", "/item", self.item),
                route("GET", "/empty", self.empty),
                route("GET", "/singleton", self.singleton),
                route("GET", "/one", self.one),
                route("GET", "/many", self.many),
            ]

    return TestResource(TestConfig)


@pytest.mark.parametrize(
    "path, expected",
    [("/item", {"id": "item"}), ("/empty", []), ("/singleton", [{"id": "single"}])],
)
def test_default_status(client, path, expected):
    res = client.get(path, headers={"accept": "application/json"})
    assert res.status_code == 200
    assert res.json == expected


def test_one(client):
    res = client.get("/one", headers={"accept": "application/json"})
    assert res.headers["ETag"] == "test"
    assert res.json == {"id": "one"}

    res = client.get("/one", headers={"accept": "application/vnd.test+json"})
    assert "ETag" not in res.headers
    assert res.json == {"id": "one"}

    res = client.get("/many", headers={"accept": "application/json"})
    assert res.status_code == 201
    assert res.json == [{"id": "many"}]

    res = client.get("/one", headers={"accept": "application/xml"})
    assert res.status_code == 406
