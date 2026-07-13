from vdg.core.router import RequestClass, route_request


def test_router_detects_sponsored_series_and_normalizes_project():
    route = route_request("[SPONSORED_SERIES]\nProject: Sleepagotchi\n\nWeekend sleep is flexible.")
    assert route.request_class is RequestClass.IMAGE_CREATE
    assert route.integration_mode == "SPONSORED_SERIES"
    assert route.project_id == "SLEEPAGOTCHI"


def test_router_uses_image_edit_when_source_image_is_present():
    route = route_request("Remove only the plastic shine.", source_image_present=True)
    assert route.request_class is RequestClass.IMAGE_EDIT
    assert route.integration_mode == "NOT_APPLICABLE"
