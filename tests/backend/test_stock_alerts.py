"""
Tests for the low-stock alerts endpoint.
"""
import pytest


class TestStockAlertsEndpoint:
    """Test suite for /api/inventory/alerts."""

    def test_get_stock_alerts_structure(self, client):
        """Test response shape and counts."""
        response = client.get("/api/inventory/alerts")
        assert response.status_code == 200

        data = response.json()
        assert data["total"] == len(data["items"])
        assert data["total"] == data["critical"] + data["low"]

        for alert in data["items"]:
            for field in ("id", "sku", "name", "category", "warehouse",
                          "quantity_on_hand", "reorder_point", "shortfall", "severity"):
                assert field in alert
            assert alert["severity"] in ("critical", "low")

    def test_alerts_only_include_items_at_or_below_reorder_point(self, client):
        """Test that every alert is genuinely low and none are missed."""
        inventory = client.get("/api/inventory").json()
        expected = {i["sku"] for i in inventory if i["quantity_on_hand"] <= i["reorder_point"]}

        alerts = client.get("/api/inventory/alerts").json()["items"]
        assert {a["sku"] for a in alerts} == expected
        for alert in alerts:
            assert alert["quantity_on_hand"] <= alert["reorder_point"]
            assert alert["shortfall"] == alert["reorder_point"] - alert["quantity_on_hand"]

    def test_alert_severity_rule(self, client):
        """Test that critical means at or below half the reorder point."""
        for alert in client.get("/api/inventory/alerts").json()["items"]:
            is_critical = alert["quantity_on_hand"] <= alert["reorder_point"] * 0.5
            assert (alert["severity"] == "critical") == is_critical

    def test_alerts_sorted_critical_first(self, client):
        """Test that critical alerts come before low ones."""
        severities = [a["severity"] for a in client.get("/api/inventory/alerts").json()["items"]]
        assert severities == sorted(severities, key=lambda s: s != "critical")

    def test_alerts_match_dashboard_low_stock_count(self, client):
        """Test that alerts agree with the dashboard summary."""
        summary = client.get("/api/dashboard/summary").json()
        assert client.get("/api/inventory/alerts").json()["total"] == summary["low_stock_items"]

    def test_alerts_filter_by_warehouse_and_category(self, client):
        """Test warehouse and category filters."""
        for alert in client.get("/api/inventory/alerts?warehouse=Tokyo").json()["items"]:
            assert alert["warehouse"] == "Tokyo"

        for alert in client.get("/api/inventory/alerts?category=Sensors").json()["items"]:
            assert alert["category"].lower() == "sensors"

    def test_alerts_with_no_matches(self, client):
        """Test a filter matching nothing returns an empty result."""
        data = client.get("/api/inventory/alerts?warehouse=Nowhere").json()
        assert data == {"total": 0, "critical": 0, "low": 0, "items": []}

    def test_alerts_route_not_shadowed_by_item_id(self, client):
        """Test that 'alerts' is not treated as an inventory item id."""
        assert client.get("/api/inventory/alerts").status_code == 200
