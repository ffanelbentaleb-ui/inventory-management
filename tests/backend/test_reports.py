"""
Tests for reports API endpoints (quarterly performance and monthly trends).
"""
import pytest


class TestReportsEndpoints:
    """Test suite for report endpoints and their global filters."""

    def test_get_quarterly_reports(self, client):
        """Test getting quarterly reports with expected structure."""
        response = client.get("/api/reports/quarterly")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

        for quarter in data:
            assert "quarter" in quarter
            assert "total_orders" in quarter
            assert "total_revenue" in quarter
            assert "avg_order_value" in quarter
            assert "fulfillment_rate" in quarter
            assert 0 <= quarter["fulfillment_rate"] <= 100

    def test_quarterly_reports_sorted(self, client):
        """Test that quarters are returned in order."""
        data = client.get("/api/reports/quarterly").json()
        quarters = [q["quarter"] for q in data]
        assert quarters == sorted(quarters)

    def test_get_monthly_trends(self, client):
        """Test getting monthly trends with expected structure."""
        response = client.get("/api/reports/monthly-trends")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

        for month in data:
            assert "month" in month
            assert "order_count" in month
            assert "revenue" in month
            assert isinstance(month["order_count"], int)

        months = [m["month"] for m in data]
        assert months == sorted(months)

    def test_monthly_trends_match_orders(self, client):
        """Test that unfiltered monthly trends add up to all orders."""
        orders = client.get("/api/orders").json()
        trends = client.get("/api/reports/monthly-trends").json()

        assert sum(m["order_count"] for m in trends) == len(orders)
        assert abs(sum(m["revenue"] for m in trends) - sum(o["total_value"] for o in orders)) < 0.01

    def test_monthly_trends_filter_by_month(self, client):
        """Test that the month filter limits the monthly trends."""
        response = client.get("/api/reports/monthly-trends?month=2025-01")
        assert response.status_code == 200

        data = response.json()
        assert all(m["month"] == "2025-01" for m in data)

        orders = client.get("/api/orders?month=2025-01").json()
        assert sum(m["order_count"] for m in data) == len(orders)

    def test_monthly_trends_filter_by_warehouse(self, client):
        """Test that the warehouse filter matches the orders endpoint."""
        orders = client.get("/api/orders?warehouse=San Francisco").json()
        trends = client.get("/api/reports/monthly-trends?warehouse=San Francisco").json()

        assert sum(m["order_count"] for m in trends) == len(orders)

    def test_quarterly_filter_by_quarter(self, client):
        """Test that a quarter filter returns only that quarter."""
        response = client.get("/api/reports/quarterly?month=Q1-2025")
        assert response.status_code == 200

        data = response.json()
        assert all(q["quarter"] == "Q1-2025" for q in data)

    def test_quarterly_multiple_filters(self, client):
        """Test combining warehouse, category and status filters."""
        url = "/api/reports/quarterly?warehouse=Tokyo&category=Sensors&status=Delivered"
        response = client.get(url)
        assert response.status_code == 200

        orders = client.get(
            "/api/orders?warehouse=Tokyo&category=Sensors&status=Delivered"
        ).json()
        data = response.json()

        assert sum(q["total_orders"] for q in data) == len(orders)
        for quarter in data:
            # Every matching order is Delivered
            assert quarter["fulfillment_rate"] == 100

    def test_reports_with_no_matching_orders(self, client):
        """Test that filters matching nothing return empty lists."""
        response = client.get("/api/reports/quarterly?warehouse=Nowhere")
        assert response.status_code == 200
        assert response.json() == []

        response = client.get("/api/reports/monthly-trends?warehouse=Nowhere")
        assert response.status_code == 200
        assert response.json() == []
