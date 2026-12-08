"""
Tests for restocking API endpoints.
"""
from datetime import date, timedelta

import pytest

import main


@pytest.fixture(autouse=True)
def reset_restock_orders():
    """Restock orders are module-global in-memory state; isolate each test."""
    main.restock_orders.clear()
    yield
    main.restock_orders.clear()


TREND_ORDER = {"increasing": 0, "stable": 1, "decreasing": 2}


class TestRestockRecommendations:
    """Test suite for GET /api/restocking/recommendations."""

    def test_get_recommendations_structure(self, client):
        """Test the response shape and item fields."""
        response = client.get("/api/restocking/recommendations?budget=20000")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, dict)
        for field in ["budget", "total_cost", "max_budget", "items"]:
            assert field in data
        assert data["budget"] == 20000
        assert isinstance(data["items"], list)
        assert len(data["items"]) > 0

        for item in data["items"]:
            for field in [
                "sku", "name", "category", "warehouse", "trend", "current_demand",
                "forecasted_demand", "quantity_on_hand", "reorder_point", "shortfall",
                "unit_cost", "recommended_quantity", "line_cost", "lead_time_days",
            ]:
                assert field in item
            assert isinstance(item["recommended_quantity"], int)
            assert 0 < item["recommended_quantity"] <= item["shortfall"]
            assert abs(item["line_cost"] - item["recommended_quantity"] * item["unit_cost"]) < 0.01

    def test_recommendations_come_from_demand_forecasts(self, client):
        """Test that every recommended SKU has a demand forecast."""
        forecast_skus = {f["item_sku"] for f in client.get("/api/demand").json()}
        data = client.get("/api/restocking/recommendations?budget=100000").json()

        for item in data["items"]:
            assert item["sku"] in forecast_skus

    def test_recommendations_priority_order(self, client):
        """Test that items are ordered by trend priority, then by shortfall descending."""
        data = client.get("/api/restocking/recommendations?budget=100000").json()
        keys = [(TREND_ORDER[i["trend"]], -i["shortfall"]) for i in data["items"]]
        assert keys == sorted(keys)
        assert data["items"][0]["trend"] == "increasing"

    @pytest.mark.parametrize("budget", [500, 5000, 12345.67, 20000, 40000])
    def test_recommendations_total_within_budget(self, client, budget):
        """Test that the recommended total never exceeds the budget."""
        data = client.get(f"/api/restocking/recommendations?budget={budget}").json()
        total = sum(i["line_cost"] for i in data["items"])

        assert abs(data["total_cost"] - total) < 0.01
        assert data["total_cost"] <= budget + 0.01

    def test_recommendations_zero_budget(self, client):
        """Test that a zero budget recommends nothing."""
        data = client.get("/api/restocking/recommendations?budget=0").json()
        assert data["items"] == []
        assert data["total_cost"] == 0
        assert data["max_budget"] > 0

    def test_recommendations_budget_covers_all_shortfalls(self, client):
        """Test that a budget of max_budget recommends every full shortfall."""
        max_budget = client.get("/api/restocking/recommendations?budget=0").json()["max_budget"]
        data = client.get(f"/api/restocking/recommendations?budget={max_budget}").json()

        for item in data["items"]:
            assert item["recommended_quantity"] == item["shortfall"]
        assert abs(data["total_cost"] - max_budget) < 0.01

    def test_recommendations_negative_budget(self, client):
        """Test that a negative budget is rejected."""
        response = client.get("/api/restocking/recommendations?budget=-1")
        assert response.status_code == 400
        assert "detail" in response.json()


class TestRestockOrders:
    """Test suite for POST/GET /api/restocking/orders."""

    def test_get_restock_orders_empty(self, client):
        """Test that there are no submitted orders initially."""
        response = client.get("/api/restocking/orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_restock_order(self, client):
        """Test submitting an order uses server-side prices and lead times."""
        inventory = {i["sku"]: i for i in client.get("/api/inventory").json()}
        payload = {
            "budget": 5000,
            "items": [
                {"sku": "WDG-001", "quantity": 10},
                {"sku": "SNR-420", "quantity": 4},
            ],
        }
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 201

        order = response.json()
        assert order["order_number"] == "RST-0001"
        assert order["status"] == "Submitted"
        assert order["budget"] == 5000
        assert len(order["items"]) == 2

        for line in order["items"]:
            assert line["unit_cost"] == inventory[line["sku"]]["unit_cost"]
            assert abs(line["line_total"] - line["quantity"] * line["unit_cost"]) < 0.01

        expected_total = sum(line["line_total"] for line in order["items"])
        assert abs(order["total_cost"] - expected_total) < 0.01

    def test_restock_order_lead_time_and_delivery(self, client):
        """Test the order lead time is the longest line lead time and delivery follows it."""
        payload = {
            "budget": 5000,
            "items": [
                {"sku": "WDG-001", "quantity": 1},   # Actuators: 21 days
                {"sku": "SNR-420", "quantity": 1},   # Sensors: 10 days
                {"sku": "PSU-501", "quantity": 1},   # Power Supplies: 7 days
            ],
        }
        order = client.post("/api/restocking/orders", json=payload).json()

        assert order["lead_time_days"] == max(line["lead_time_days"] for line in order["items"])
        assert order["lead_time_days"] == 21
        expected = (date.today() + timedelta(days=order["lead_time_days"])).isoformat()
        assert order["expected_delivery"] == expected

    def test_created_order_is_listed_newest_first(self, client):
        """Test that submitted orders appear in the list, newest first."""
        for qty in (1, 2):
            payload = {"budget": 1000, "items": [{"sku": "GSK-203", "quantity": qty}]}
            assert client.post("/api/restocking/orders", json=payload).status_code == 201

        orders = client.get("/api/restocking/orders").json()
        assert [o["order_number"] for o in orders] == ["RST-0002", "RST-0001"]

    def test_create_restock_order_unknown_sku(self, client):
        """Test that an unknown SKU is rejected and nothing is stored."""
        payload = {"budget": 1000, "items": [{"sku": "NOPE-999", "quantity": 1}]}
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 400
        assert "NOPE-999" in response.json()["detail"]
        assert client.get("/api/restocking/orders").json() == []

    def test_create_restock_order_over_budget(self, client):
        """Test that an order exceeding the budget is rejected."""
        payload = {"budget": 10, "items": [{"sku": "WDG-001", "quantity": 10}]}
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 400
        assert "budget" in response.json()["detail"].lower()
        assert client.get("/api/restocking/orders").json() == []

    @pytest.mark.parametrize("payload", [
        {"budget": 1000, "items": []},
        {"budget": 1000, "items": [{"sku": "WDG-001", "quantity": 0}]},
        {"budget": 1000, "items": [{"sku": "WDG-001", "quantity": -3}]},
        {"budget": -1, "items": [{"sku": "WDG-001", "quantity": 1}]},
        {"items": [{"sku": "WDG-001", "quantity": 1}]},
    ])
    def test_create_restock_order_invalid_body(self, client, payload):
        """Test that invalid request bodies fail validation."""
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 422

    def test_recommendation_can_be_ordered_as_is(self, client):
        """Test the recommended selection is accepted by the order endpoint."""
        rec = client.get("/api/restocking/recommendations?budget=15000").json()
        payload = {
            "budget": rec["budget"],
            "items": [{"sku": i["sku"], "quantity": i["recommended_quantity"]} for i in rec["items"]],
        }
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 201
        assert abs(response.json()["total_cost"] - rec["total_cost"]) < 0.01
