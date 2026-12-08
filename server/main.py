import math
from datetime import date, datetime, timedelta
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
from pydantic import BaseModel, Field
from mock_data import inventory_items, orders, demand_forecasts, backlog_items, spending_summary, monthly_spending, category_spending, recent_transactions, purchase_orders

app = FastAPI(title="Factory Inventory Management System")

# Quarter mapping for date filtering
QUARTER_MAP = {
    'Q1-2025': ['2025-01', '2025-02', '2025-03'],
    'Q2-2025': ['2025-04', '2025-05', '2025-06'],
    'Q3-2025': ['2025-07', '2025-08', '2025-09'],
    'Q4-2025': ['2025-10', '2025-11', '2025-12']
}

def filter_by_month(items: list, month: Optional[str]) -> list:
    """Filter items by month/quarter based on order_date field"""
    if not month or month == 'all':
        return items

    if month.startswith('Q'):
        # Handle quarters
        if month in QUARTER_MAP:
            months = QUARTER_MAP[month]
            return [item for item in items if any(m in item.get('order_date', '') for m in months)]
    else:
        # Direct month match
        return [item for item in items if month in item.get('order_date', '')]

    return items

def apply_filters(items: list, warehouse: Optional[str] = None, category: Optional[str] = None,
                 status: Optional[str] = None) -> list:
    """Apply common filters to a list of items"""
    filtered = items

    if warehouse and warehouse != 'all':
        filtered = [item for item in filtered if item.get('warehouse') == warehouse]

    if category and category != 'all':
        filtered = [item for item in filtered if item.get('category', '').lower() == category.lower()]

    if status and status != 'all':
        filtered = [item for item in filtered if item.get('status', '').lower() == status.lower()]

    return filtered

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Data models
class InventoryItem(BaseModel):
    id: str
    sku: str
    name: str
    category: str
    warehouse: str
    quantity_on_hand: int
    reorder_point: int
    unit_cost: float
    location: str
    last_updated: str

class Order(BaseModel):
    id: str
    order_number: str
    customer: str
    items: List[dict]
    status: str
    order_date: str
    expected_delivery: str
    total_value: float
    actual_delivery: Optional[str] = None
    warehouse: Optional[str] = None
    category: Optional[str] = None

class DemandForecast(BaseModel):
    id: str
    item_sku: str
    item_name: str
    current_demand: int
    forecasted_demand: int
    trend: str
    period: str

class BacklogItem(BaseModel):
    id: str
    order_id: str
    item_sku: str
    item_name: str
    quantity_needed: int
    quantity_available: int
    days_delayed: int
    priority: str
    has_purchase_order: Optional[bool] = False

class PurchaseOrder(BaseModel):
    id: str
    backlog_item_id: str
    supplier_name: str
    quantity: int
    unit_cost: float
    expected_delivery_date: str
    status: str
    created_date: str
    notes: Optional[str] = None

class CreatePurchaseOrderRequest(BaseModel):
    backlog_item_id: str
    supplier_name: str
    quantity: int
    unit_cost: float
    expected_delivery_date: str
    notes: Optional[str] = None

# Restocking
# Submitted restock orders live in memory only and are cleared on server restart.
restock_orders: list = []

CATEGORY_LEAD_TIME_DAYS = {
    'Circuit Boards': 14,
    'Sensors': 10,
    'Controllers': 12,
    'Actuators': 21,
    'Power Supplies': 7,
}
DEFAULT_LEAD_TIME_DAYS = 14
TREND_PRIORITY = {'increasing': 0, 'stable': 1, 'decreasing': 2}

class RestockRecommendation(BaseModel):
    sku: str
    name: str
    category: str
    warehouse: str
    trend: str
    current_demand: int
    forecasted_demand: int
    quantity_on_hand: int
    reorder_point: int
    shortfall: int
    unit_cost: float
    recommended_quantity: int
    line_cost: float
    lead_time_days: int

class RestockRecommendationResponse(BaseModel):
    budget: float
    total_cost: float
    max_budget: float
    items: List[RestockRecommendation]

class RestockOrderItemRequest(BaseModel):
    sku: str
    quantity: int = Field(gt=0)

class CreateRestockOrderRequest(BaseModel):
    budget: float = Field(ge=0)
    items: List[RestockOrderItemRequest] = Field(min_length=1)

class RestockOrderLine(BaseModel):
    sku: str
    name: str
    category: str
    quantity: int
    unit_cost: float
    line_total: float
    lead_time_days: int

class RestockOrder(BaseModel):
    id: str
    order_number: str
    items: List[RestockOrderLine]
    total_cost: float
    budget: float
    status: str
    submitted_date: str
    lead_time_days: int
    expected_delivery: str

def get_lead_time_days(category: str) -> int:
    return CATEGORY_LEAD_TIME_DAYS.get(category, DEFAULT_LEAD_TIME_DAYS)

def build_restock_candidates() -> list:
    """Join demand forecasts to inventory and return items that need restocking, most urgent first."""
    inventory_by_sku = {item['sku']: item for item in inventory_items}
    candidates = []
    for forecast in demand_forecasts:
        item = inventory_by_sku.get(forecast['item_sku'])
        if not item:
            continue
        # Cover next period's demand and return stock to the reorder (safety) level.
        shortfall = max(0, forecast['forecasted_demand'] + item['reorder_point'] - item['quantity_on_hand'])
        if shortfall <= 0:
            continue
        candidates.append({
            'sku': item['sku'],
            'name': item['name'],
            'category': item['category'],
            'warehouse': item['warehouse'],
            'trend': forecast['trend'],
            'current_demand': forecast['current_demand'],
            'forecasted_demand': forecast['forecasted_demand'],
            'quantity_on_hand': item['quantity_on_hand'],
            'reorder_point': item['reorder_point'],
            'shortfall': shortfall,
            'unit_cost': item['unit_cost'],
            'lead_time_days': get_lead_time_days(item['category']),
        })
    candidates.sort(key=lambda c: (TREND_PRIORITY.get(c['trend'], len(TREND_PRIORITY)), -c['shortfall']))
    return candidates

# API endpoints
@app.get("/")
def root():
    return {"message": "Factory Inventory Management System API", "version": "1.0.0"}

@app.get("/api/inventory", response_model=List[InventoryItem])
def get_inventory(
    warehouse: Optional[str] = None,
    category: Optional[str] = None
):
    """Get all inventory items with optional filtering"""
    return apply_filters(inventory_items, warehouse, category)

class StockAlert(BaseModel):
    id: str
    sku: str
    name: str
    category: str
    warehouse: str
    quantity_on_hand: int
    reorder_point: int
    shortfall: int
    severity: str  # 'critical' (at or below half the reorder point) or 'low'

class StockAlertResponse(BaseModel):
    total: int
    critical: int
    low: int
    items: List[StockAlert]

@app.get("/api/inventory/alerts", response_model=StockAlertResponse)
def get_stock_alerts(
    warehouse: Optional[str] = None,
    category: Optional[str] = None
):
    """Items at or below their reorder point, most severe first"""
    alerts = []
    for item in apply_filters(inventory_items, warehouse, category):
        if item['quantity_on_hand'] > item['reorder_point']:
            continue
        critical = item['quantity_on_hand'] <= item['reorder_point'] * 0.5
        alerts.append({
            'id': item['id'],
            'sku': item['sku'],
            'name': item['name'],
            'category': item['category'],
            'warehouse': item['warehouse'],
            'quantity_on_hand': item['quantity_on_hand'],
            'reorder_point': item['reorder_point'],
            'shortfall': item['reorder_point'] - item['quantity_on_hand'],
            'severity': 'critical' if critical else 'low'
        })

    alerts.sort(key=lambda a: (a['severity'] != 'critical', -a['shortfall'], a['sku']))
    critical_count = sum(1 for a in alerts if a['severity'] == 'critical')
    return {
        'total': len(alerts),
        'critical': critical_count,
        'low': len(alerts) - critical_count,
        'items': alerts
    }

@app.get("/api/inventory/{item_id}", response_model=InventoryItem)
def get_inventory_item(item_id: str):
    """Get a specific inventory item"""
    item = next((item for item in inventory_items if item["id"] == item_id), None)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item

@app.get("/api/orders", response_model=List[Order])
def get_orders(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get all orders with optional filtering"""
    filtered_orders = apply_filters(orders, warehouse, category, status)
    filtered_orders = filter_by_month(filtered_orders, month)
    return filtered_orders

@app.get("/api/orders/{order_id}", response_model=Order)
def get_order(order_id: str):
    """Get a specific order"""
    order = next((order for order in orders if order["id"] == order_id), None)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order

@app.get("/api/demand", response_model=List[DemandForecast])
def get_demand_forecasts():
    """Get demand forecasts"""
    return demand_forecasts

@app.get("/api/backlog", response_model=List[BacklogItem])
def get_backlog():
    """Get backlog items with purchase order status"""
    # Add has_purchase_order flag to each backlog item
    result = []
    for item in backlog_items:
        item_dict = dict(item)
        # Check if this backlog item has a purchase order
        has_po = any(po["backlog_item_id"] == item["id"] for po in purchase_orders)
        item_dict["has_purchase_order"] = has_po
        result.append(item_dict)
    return result

@app.get("/api/dashboard/summary")
def get_dashboard_summary(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get summary statistics for dashboard with optional filtering"""
    # Filter inventory
    filtered_inventory = apply_filters(inventory_items, warehouse, category)

    # Filter orders
    filtered_orders = apply_filters(orders, warehouse, category, status)
    filtered_orders = filter_by_month(filtered_orders, month)

    total_inventory_value = sum(item["quantity_on_hand"] * item["unit_cost"] for item in filtered_inventory)
    low_stock_items = len([item for item in filtered_inventory if item["quantity_on_hand"] <= item["reorder_point"]])
    pending_orders = len([order for order in filtered_orders if order["status"] in ["Processing", "Backordered"]])
    total_backlog_items = len(backlog_items)

    return {
        "total_inventory_value": round(total_inventory_value, 2),
        "low_stock_items": low_stock_items,
        "pending_orders": pending_orders,
        "total_backlog_items": total_backlog_items,
        "total_orders_value": sum(order["total_value"] for order in filtered_orders)
    }

@app.get("/api/spending/summary")
def get_spending_summary():
    """Get spending summary statistics"""
    return spending_summary

@app.get("/api/spending/monthly")
def get_monthly_spending():
    """Get monthly spending breakdown"""
    return monthly_spending

@app.get("/api/spending/categories")
def get_category_spending():
    """Get spending by category"""
    return category_spending

@app.get("/api/spending/transactions")
def get_recent_transactions():
    """Get recent transactions"""
    return recent_transactions

MONTH_TO_QUARTER = {m: q for q, months in QUARTER_MAP.items() for m in months}

def get_filtered_report_orders(warehouse, category, status, month) -> list:
    """Orders narrowed by the same global filters used by /api/orders"""
    filtered = apply_filters(orders, warehouse, category, status)
    return filter_by_month(filtered, month)

@app.get("/api/reports/quarterly")
def get_quarterly_reports(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get quarterly performance reports (supports the global filters)"""
    quarters = {}

    for order in get_filtered_report_orders(warehouse, category, status, month):
        quarter = MONTH_TO_QUARTER.get(order.get('order_date', '')[:7])
        if quarter is None:
            continue

        data = quarters.setdefault(quarter, {
            'quarter': quarter,
            'total_orders': 0,
            'total_revenue': 0,
            'delivered_orders': 0,
            'avg_order_value': 0,
            'fulfillment_rate': 0
        })
        data['total_orders'] += 1
        data['total_revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            data['delivered_orders'] += 1

    result = []
    for data in quarters.values():
        data['total_revenue'] = round(data['total_revenue'], 2)
        data['avg_order_value'] = round(data['total_revenue'] / data['total_orders'], 2)
        data['fulfillment_rate'] = round((data['delivered_orders'] / data['total_orders']) * 100, 1)
        result.append(data)

    result.sort(key=lambda x: x['quarter'])
    return result

@app.get("/api/reports/monthly-trends")
def get_monthly_trends(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get month-over-month trends (supports the global filters)"""
    months = {}

    for order in get_filtered_report_orders(warehouse, category, status, month):
        order_date = order.get('order_date', '')
        if not order_date:
            continue

        key = order_date[:7]  # YYYY-MM
        data = months.setdefault(key, {
            'month': key,
            'order_count': 0,
            'revenue': 0,
            'delivered_count': 0
        })
        data['order_count'] += 1
        data['revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            data['delivered_count'] += 1

    result = list(months.values())
    for data in result:
        data['revenue'] = round(data['revenue'], 2)
    result.sort(key=lambda x: x['month'])
    return result

@app.get("/api/restocking/recommendations", response_model=RestockRecommendationResponse)
def get_restock_recommendations(budget: float = 0):
    """Recommend restock quantities from demand forecasts, greedily filling the budget by priority."""
    if budget < 0:
        raise HTTPException(status_code=400, detail="Budget must be zero or greater")

    candidates = build_restock_candidates()
    max_budget = round(sum(c['shortfall'] * c['unit_cost'] for c in candidates), 2)

    remaining = budget
    items = []
    for candidate in candidates:
        unit_cost = candidate['unit_cost']
        quantity = min(candidate['shortfall'], math.floor(remaining / unit_cost + 1e-9))
        if quantity <= 0:
            continue
        line_cost = round(quantity * unit_cost, 2)
        remaining -= line_cost
        items.append({**candidate, 'recommended_quantity': quantity, 'line_cost': line_cost})

    return {
        'budget': budget,
        'total_cost': round(sum(i['line_cost'] for i in items), 2),
        'max_budget': max_budget,
        'items': items,
    }

@app.get("/api/restocking/orders", response_model=List[RestockOrder])
def get_restock_orders():
    """Get submitted restock orders, newest first."""
    return list(reversed(restock_orders))

@app.post("/api/restocking/orders", response_model=RestockOrder, status_code=201)
def create_restock_order(request: CreateRestockOrderRequest):
    """Submit a restock order. Prices and lead times come from server-side inventory data."""
    inventory_by_sku = {item['sku']: item for item in inventory_items}

    lines = []
    for requested in request.items:
        item = inventory_by_sku.get(requested.sku)
        if not item:
            raise HTTPException(status_code=400, detail=f"Unknown SKU {requested.sku}")
        lines.append({
            'sku': item['sku'],
            'name': item['name'],
            'category': item['category'],
            'quantity': requested.quantity,
            'unit_cost': item['unit_cost'],
            'line_total': round(requested.quantity * item['unit_cost'], 2),
            'lead_time_days': get_lead_time_days(item['category']),
        })

    total_cost = round(sum(line['line_total'] for line in lines), 2)
    if total_cost > request.budget:
        raise HTTPException(
            status_code=400,
            detail=f"Order total {total_cost:.2f} exceeds budget {request.budget:.2f}"
        )

    lead_time_days = max(line['lead_time_days'] for line in lines)
    order_index = len(restock_orders) + 1
    order = {
        'id': f"RST-{order_index}",
        'order_number': f"RST-{order_index:04d}",
        'items': lines,
        'total_cost': total_cost,
        'budget': request.budget,
        'status': 'Submitted',
        'submitted_date': datetime.now().isoformat(timespec='seconds'),
        'lead_time_days': lead_time_days,
        'expected_delivery': (date.today() + timedelta(days=lead_time_days)).isoformat(),
    }
    restock_orders.append(order)
    return order

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
