import pytest
from app.services.db_service import DBService

def test_get_pricing_data_exact_match():
    # Test an existing route based on test data
    res = DBService.get_pricing_data("SEA-LAX-FAST")
    assert "error" not in res
    assert "matched_route" in res
    assert res["matched_route"] == "SEA-LAX-FAST"

def test_get_pricing_data_not_found():
    res = DBService.get_pricing_data("INVALID_ROUTE_123")
    assert "error" in res

def test_get_tracking_info_found():
    # Test tracking for an existing waybill "SZ2501250001" which we saw in the DB
    res = DBService.get_tracking_info("SZ2501250001")
    assert "error" not in res
    assert "events" in res

def test_get_tracking_info_not_found():
    res = DBService.get_tracking_info("INVALID_WAYBILL")
    assert "error" in res

def test_get_financial_summary():
    res = DBService.get_financial_summary()
    assert "error" not in res
    assert "overview" in res
    assert "client_orders" in res

def test_get_outstanding_invoices():
    res = DBService.get_outstanding_invoices()
    assert isinstance(res, list)
    # Check if there's any logic flaw, shouldn't error out
