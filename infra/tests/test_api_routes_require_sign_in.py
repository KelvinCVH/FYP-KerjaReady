def test_every_route_except_health_requires_sign_in(template):
    routes = template.find_resources("AWS::ApiGatewayV2::Route")

    assert routes, "No API routes found"
    for route in routes.values():
        props = route["Properties"]
        if props["RouteKey"] == "GET /health":
            assert props.get("AuthorizationType", "NONE") == "NONE"
        else:
            assert props.get("AuthorizationType") == "JWT", f"{props['RouteKey']} is public"
