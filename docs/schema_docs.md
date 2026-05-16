# Database Schema Documentation

## Table: orders
**Description:** Records all customer purchase transactions. This is the primary revenue table.
**Business Rules:**
- Records are never deleted. Use status='cancelled' for cancellations.
- Negative amount values indicate refunds or chargebacks.
- customer_id can be null for guest checkout orders. These cannot be attributed to a CRM record.
- amount represents the final charged amount in USD after discounts.

**Columns:**
- id: Primary key. Auto-incremented.
- customer_id: FK to customers.id. Nullable for guest checkouts.
- status: Lifecycle state. Values: pending, completed, cancelled.
- amount: Final transaction value in USD. Negative means refund.
- created_at: UTC timestamp of order creation.

**Known Issues:**
- As of Q1 2026, approximately 20-30% of rows have null customer_id due to a guest checkout bug introduced in v2.3 of the payment service.
- The ETL job that populates this table runs at 2am UTC. Data from the previous day may be incomplete before this time.

## Table: customers
**Description:** Stores CRM records for registered customers, including primary identity and demographic information.

**Business Rules:**
- Email Uniqueness: The email column should technically be unique, but historical data may contain duplicates where the same email is tied to multiple IDs.
- Geography: The country column uses ISO 3166-1 alpha-2 or full country names. This is used for tax and shipping calculations.
- Identity: Records where name is NULL represent customers who signed up via social login but have not completed their profile setup.

**Columns:**
- id: Primary key. Unique identifier for the customer.
- name: Full name of the customer. May be NULL for incomplete profiles.
- email: Primary contact address. Used for account login and notifications.
- country: Residential country of the customer. Critical for regional reporting.
- created_at: UTC timestamp when the customer account was first created.

**Known Issues:**
- Duplicate Emails: Approximately 5-10% of records share an email address with another ID.
- Null Contact Data: Some imported legacy records may lack email addresses entirely.

## Table: products
**Description:** The master catalog for all physical items available for sale. Used for inventory management and pricing.

**Business Rules:**
- Pricing: The price column represents the standard MSRP.
- Stock Management: A stock_count of 0 indicates an out-of-stock status on the storefront.
- Validation: Prices should always be positive. Negative prices are considered data entry errors and should be excluded from stock value calculations.

**Columns:**
- id: Primary key. Unique product SKU or identifier.
- name: The display name of the product.
- price: Unit price in USD.
- category: Product classification, such as Electronics or Furniture.
- stock_count: Current quantity available in the warehouse.

**Known Issues:**
- Negative Pricing: A bug in the inventory upload tool occasionally records negative values for clearance items.
- Categorization: Items added via the quick-add flow often have NULL categories and require manual cleanup.
- Missing Stock Data: Furniture items sourced from third-party vendors frequently show NULL stock counts due to API sync lag.

## Table: order_items
**Description:** Records the individual products and quantities associated with each order. This table provides the granular breakdown of the total order amount.

**Business Rules:**
- Each row represents a unique product line item within a specific order.
- The sum of '(quantity * unit_price)' for all items associated with a single 'order_id' must equal the 'amount' recorded in the 'orders' table.
- Negative 'quantity' values are used to represent returns or adjustments, corresponding to negative 'amount' values in the 'orders' table.
- The 'unit_price' represents the actual price charged per unit at the time of transaction, which may differ from the current price in the 'products' table due to discounts or promotions.

**Columns:**
- order_item_id: Primary key. Unique identifier for each line item.
- order_id: FK to orders.id. Links the item to its parent order.
- product_id: FK to products.id. Identifies the product sold.
- quantity: Number of units purchased. Negative values indicate returns.
- unit_price: The price per unit at the time of transaction in USD.

**Known Issues:**
- Price Variance: Discrepancies between 'unit_price' here and 'price' in the 'products' table are expected due to historical pricing and discounts.
