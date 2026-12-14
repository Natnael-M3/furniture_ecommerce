# ND Furniture — Final Database Design Specification

- **Project:** ND Furniture Single-Vendor E-Commerce & Business Management Platform
- **Database Engine:** PostgreSQL 16 (Django ORM)
- **Currency:** ETB (`DecimalField(max_digits=14, decimal_places=2)`)
- **Schema Scope:** 12 Django Modules · 39 Database Tables · 342 Columns · 56 Foreign/1:1 Keys · 20 Explicit DB Constraints
- **Generated:** 2026-12-14 12:09

---

## 1. Module Overview

| Module | App | Tables | Purpose |
| :--- | :--- | ---: | :--- |
| 1. Accounts & Customer Addresses | `accounts` | 2 | Custom email-based authentication, Admin/Customer roles, and saved delivery addresses. |
| 2. Furniture Categories, Products & Dynamic Variants | `catalog` | 7 | Self-referencing category hierarchy, ready-made products, dynamic product attributes, SKUs with dimensions, and product gallery images. |
| 3. Inventory, Stock Movements & Raw Materials | `inventory` | 5 | Live variant stock (on-hand minus reserved), weighted-average unit cost, restock alerts, and workshop raw-material Stock In / Stock Out ledger. |
| 4. Suppliers & Purchasing | `purchasing` | 3 | External suppliers, purchase orders, and purchase line items updating weighted-average cost on receipt. |
| 5. In-House Manufacturing Costing | `manufacturing` | 1 | Workshop batch production records tracking material, labor, and overhead costs per manufactured variant. |
| 6. Shopping Cart | `cart` | 2 | Persistent one-per-customer shopping cart with unique variant rows. |
| 7. Ready-Made Orders & Returns | `orders` | 3 | Checkout orders with address/price/cost snapshots, status lifecycle, and customer return requests. |
| 8. Custom Design Gallery, Bookings, Quotations & Design Arts | `custom_furniture` | 8 | Custom design inspirations, quotation-first booking requests, quotations, confirmed custom orders, and international Design Art bookings. |
| 9. Chapa & Multi-Channel Payments | `payments` | 3 | Exclusive payment records (ready-made OR custom order), initialization/verification attempts, and idempotent webhook logs. |
| 10. Delivery & Installation Tracking | `deliveries` | 1 | Exclusive delivery and installation scheduling linked to either a ready-made order or a custom order. |
| 11. Operating Expenses, Rent & Audit Logs | `finance` | 3 | Recurring showroom/workshop rent, utilities, operating expenses, and admin audit trail. |
| 12. Verified Customer Reviews | `reviews` | 1 | 1–5 star product reviews restricted to verified purchasers. |

## 2. Core Business & Integrity Rules

- **Dual Sales Workflows:** Ready-made furniture uses `Cart` → `Order` → `Payment` → `Delivery`; Custom bookings use `CustomDesign` / `DesignArt` → `CustomFurnitureRequest` / `DesignArtBooking` → `Quotation` → `CustomOrder` (created only upon quotation acceptance).
- **Stock Reservation Formula:** `quantity_available = quantity_on_hand - quantity_reserved` with `chk_reserved_lte_on_hand` enforced at DB level and `select_for_update()` inside `transaction.atomic()`.
- **Historical Order Snapshots:** `OrderItem` preserves `product_name_snapshot`, `variant_snapshot`, `unit_selling_price`, and `unit_cost_snapshot`; `Order` and `CustomOrder` preserve `delivery_address_snapshot`.
- **Weighted-Average & Manufacturing Costing:** `Inventory.average_unit_cost` updates on supplier purchase receipt (`PurchaseItem`) and workshop batch production (`ManufacturingCost`); raw material movements (`RawMaterial`, `MaterialMovement`) track workshop inputs independently.
- **Payment & Delivery Exclusivity:** Check constraints `chk_payment_exactly_one_order_type` and `chk_delivery_exactly_one_order_type` prevent linking a single `Payment` or `Delivery` to both an `Order` and a `CustomOrder`.
- **Profitability & Overhead Allocation:** `Gross Profit = Net Sales - COGS`, `Operating Profit = Gross Profit - Operating Expenses`, `Product Contribution = Product Gross Profit - Revenue-Allocated Overhead` (preventing double-counting rent).

## 3. Entity-Relationship Diagram (Mermaid)

```mermaid
erDiagram
    ACCOUNTS_USER {
        bigint id PK
        charfield password
        datetimefield last_login
        booleanfield is_superuser
        charfield email UK
        charfield full_name
        charfield phone
        charfield role
        booleanfield is_active
        booleanfield is_staff
        datetimefield date_joined
    }
    ACCOUNTS_CUSTOMERADDRESS {
        bigint id PK
        bigint user_id FK
        charfield label
        charfield recipient_name
        charfield phone
        charfield city
        charfield sub_city
        charfield address_line
        textfield notes
        booleanfield is_default
        datetimefield created_at
    }
    CATALOG_CATEGORY {
        bigint id PK
        charfield name
        textfield description
        bigint parent_category_id FK
        imagefield image
        slugfield slug UK
        booleanfield is_active
        datetimefield created_at
    }
    CATALOG_PRODUCT {
        bigint id PK
        charfield name
        bigint category_id FK
        textfield description
        slugfield slug UK
        charfield product_code UK
        charfield sales_type
        booleanfield is_active
        booleanfield is_featured
        datetimefield created_at
        datetimefield updated_at
    }
    CATALOG_PRODUCTATTRIBUTE {
        bigint id PK
        bigint product_id FK
        charfield name
        booleanfield is_required
    }
    CATALOG_ATTRIBUTEVALUE {
        bigint id PK
        bigint attribute_id FK
        charfield value
    }
    CATALOG_PRODUCTVARIANT {
        bigint id PK
        bigint product_id FK
        charfield sku UK
        decimal selling_price
        decimal width
        decimal height
        decimal depth
        booleanfield is_active
        datetimefield created_at
        datetimefield updated_at
    }
    CATALOG_VARIANTATTRIBUTEVALUE {
        bigint id PK
        bigint variant_id FK
        bigint attribute_value_id FK
    }
    CATALOG_PRODUCTIMAGE {
        bigint id PK
        bigint product_id FK
        bigint variant_id FK
        imagefield image
        booleanfield is_primary
        positiveintegerfield display_order
    }
    INVENTORY_INVENTORY {
        bigint id PK
        bigint variant_id FK
        positiveintegerfield quantity_on_hand
        positiveintegerfield quantity_reserved
        decimal average_unit_cost
        positiveintegerfield reorder_level
        datetimefield updated_at
    }
    INVENTORY_STOCKMOVEMENT {
        bigint id PK
        bigint variant_id FK
        charfield movement_type
        integerfield quantity
        decimal unit_cost
        charfield reference
        textfield notes
        bigint created_by_id FK
        datetimefield created_at
    }
    INVENTORY_RESTOCKNOTIFICATION {
        bigint id PK
        bigint customer_id FK
        charfield email
        bigint variant_id FK
        booleanfield is_notified
        datetimefield notified_at
        datetimefield created_at
    }
    INVENTORY_RAWMATERIAL {
        bigint id PK
        charfield name
        charfield sku UK
        charfield unit
        decimal quantity_on_hand
        decimal reorder_level
        decimal unit_cost
        bigint supplier_id FK
        booleanfield is_active
        datetimefield updated_at
    }
    INVENTORY_MATERIALMOVEMENT {
        bigint id PK
        bigint material_id FK
        charfield movement_type
        decimal quantity
        decimal unit_cost
        charfield reference
        textfield notes
        bigint created_by_id FK
        datetimefield created_at
    }
    PURCHASING_SUPPLIER {
        bigint id PK
        charfield name
        charfield contact_person
        charfield phone
        charfield address
        charfield email
        booleanfield is_active
        datetimefield created_at
    }
    PURCHASING_PURCHASE {
        bigint id PK
        bigint supplier_id FK
        charfield purchase_number UK
        datefield purchase_date
        decimal total_amount
        charfield status
        textfield notes
        bigint created_by_id FK
        datetimefield received_at
        datetimefield created_at
    }
    PURCHASING_PURCHASEITEM {
        bigint id PK
        bigint purchase_id FK
        bigint product_variant_id FK
        positiveintegerfield quantity
        decimal unit_cost
        decimal total_cost
    }
    MANUFACTURING_MANUFACTURINGCOST {
        bigint id PK
        bigint product_variant_id FK
        charfield batch_number UK
        decimal material_cost
        decimal labor_cost
        decimal other_production_cost
        decimal total_production_cost
        positiveintegerfield quantity_produced
        decimal unit_production_cost
        datefield production_date
        textfield notes
        bigint recorded_by_id FK
        datetimefield created_at
    }
    CART_CART {
        bigint id PK
        bigint customer_id FK
        datetimefield created_at
        datetimefield updated_at
    }
    CART_CARTITEM {
        bigint id PK
        bigint cart_id FK
        bigint product_variant_id FK
        positiveintegerfield quantity
        datetimefield added_at
    }
    ORDERS_ORDER {
        bigint id PK
        charfield order_number UK
        bigint customer_id FK
        decimal subtotal
        decimal discount
        decimal delivery_fee
        decimal total_amount
        charfield payment_status
        charfield order_status
        jsonfield delivery_address_snapshot
        textfield notes
        datetimefield created_at
        datetimefield updated_at
    }
    ORDERS_ORDERITEM {
        bigint id PK
        bigint order_id FK
        bigint product_variant_id FK
        charfield product_name_snapshot
        charfield variant_snapshot
        positiveintegerfield quantity
        decimal unit_selling_price
        decimal unit_cost_snapshot
        decimal subtotal
    }
    ORDERS_RETURNREQUEST {
        bigint id PK
        bigint order_item_id FK
        bigint customer_id FK
        positiveintegerfield quantity
        textfield reason
        charfield status
        decimal refund_amount
        textfield admin_notes
        datetimefield created_at
        datetimefield updated_at
    }
    CUSTOM_FURNITURE_CUSTOMDESIGN {
        bigint id PK
        charfield name
        bigint category_id FK
        textfield description
        imagefield cover_image
        charfield reference_url
        booleanfield is_active
        datetimefield created_at
    }
    CUSTOM_FURNITURE_CUSTOMDESIGNIMAGE {
        bigint id PK
        bigint design_id FK
        imagefield image
        positiveintegerfield display_order
    }
    CUSTOM_FURNITURE_CUSTOMFURNITUREREQUEST {
        bigint id PK
        charfield request_number UK
        bigint customer_id FK
        bigint selected_design_id FK
        bigint furniture_type_id FK
        textfield description
        charfield preferred_material
        charfield preferred_color
        decimal width
        decimal height
        decimal depth
        positiveintegerfield quantity
        charfield customer_reference_url
        charfield contact_phone
        charfield preferred_contact_method
        charfield status
        textfield admin_notes
        datetimefield created_at
        datetimefield updated_at
    }
    CUSTOM_FURNITURE_CUSTOMREQUESTIMAGE {
        bigint id PK
        bigint request_id FK
        imagefield image
        datetimefield uploaded_at
    }
    CUSTOM_FURNITURE_QUOTATION {
        bigint id PK
        bigint request_id FK
        charfield quotation_number UK
        decimal material_cost
        decimal labor_cost
        decimal other_cost
        decimal delivery_cost
        decimal total_amount
        decimal deposit_amount
        decimal balance_amount
        datefield valid_until
        charfield status
        textfield admin_notes
        datetimefield created_at
        datetimefield updated_at
    }
    CUSTOM_FURNITURE_CUSTOMORDER {
        bigint id PK
        charfield order_number UK
        bigint customer_id FK
        bigint request_id FK
        bigint accepted_quotation_id FK
        decimal total_amount
        decimal deposit_required
        decimal deposit_paid
        decimal balance_due
        charfield production_status
        charfield delivery_status
        jsonfield delivery_address_snapshot
        datetimefield created_at
        datetimefield updated_at
    }
    CUSTOM_FURNITURE_DESIGNART {
        bigint id PK
        charfield title
        charfield origin_country
        bigint category_id FK
        textfield description
        imagefield image
        decimal estimated_price
        positiveintegerfield lead_time_days
        booleanfield is_active
        datetimefield created_at
    }
    CUSTOM_FURNITURE_DESIGNARTBOOKING {
        bigint id PK
        charfield booking_number UK
        bigint design_art_id FK
        bigint customer_id FK
        charfield contact_phone
        charfield preferred_color
        charfield preferred_material
        charfield dimensions_notes
        positiveintegerfield quantity
        textfield notes
        decimal agreed_price
        charfield status
        textfield admin_notes
        datetimefield created_at
        datetimefield updated_at
    }
    PAYMENTS_PAYMENT {
        bigint id PK
        bigint customer_id FK
        bigint ready_made_order_id FK
        bigint custom_order_id FK
        decimal amount
        charfield currency
        charfield payment_provider
        charfield transaction_reference UK
        charfield payment_type
        charfield status
        charfield checkout_url
        datetimefield paid_at
        datetimefield created_at
    }
    PAYMENTS_PAYMENTATTEMPT {
        bigint id PK
        bigint payment_id FK
        charfield attempt_reference UK
        charfield status
        jsonfield gateway_response
        datetimefield created_at
    }
    PAYMENTS_PAYMENTWEBHOOKEVENT {
        bigint id PK
        charfield event_reference UK
        jsonfield payload
        booleanfield processed
        datetimefield received_at
    }
    DELIVERIES_DELIVERY {
        bigint id PK
        bigint ready_made_order_id FK
        bigint custom_order_id FK
        charfield delivery_status
        charfield tracking_reference UK
        charfield driver_name
        charfield driver_phone
        datefield scheduled_date
        datetimefield delivered_at
        textfield installation_notes
        datetimefield created_at
        datetimefield updated_at
    }
    FINANCE_EXPENSECATEGORY {
        bigint id PK
        charfield name UK
        textfield description
        booleanfield is_active
    }
    FINANCE_OPERATINGEXPENSE {
        bigint id PK
        bigint category_id FK
        charfield description
        decimal amount
        datefield expense_date
        charfield frequency
        datefield start_date
        datefield end_date
        booleanfield is_active
        bigint created_by_id FK
        datetimefield created_at
    }
    FINANCE_AUDITLOG {
        bigint id PK
        bigint actor_id FK
        charfield action
        charfield model_name
        charfield object_id
        jsonfield changes
        datetimefield created_at
    }
    REVIEWS_REVIEW {
        bigint id PK
        bigint customer_id FK
        bigint product_id FK
        positivesmallintegerfield rating
        textfield comment
        booleanfield is_verified_purchase
        datetimefield created_at
        datetimefield updated_at
    }
    ACCOUNTS_USER ||--o{ ACCOUNTS_CUSTOMERADDRESS : "user_id"
    CATALOG_CATEGORY ||--o{ CATALOG_CATEGORY : "parent_category_id"
    CATALOG_CATEGORY ||--o{ CATALOG_PRODUCT : "category_id"
    CATALOG_PRODUCT ||--o{ CATALOG_PRODUCTATTRIBUTE : "product_id"
    CATALOG_PRODUCTATTRIBUTE ||--o{ CATALOG_ATTRIBUTEVALUE : "attribute_id"
    CATALOG_PRODUCT ||--o{ CATALOG_PRODUCTVARIANT : "product_id"
    CATALOG_PRODUCTVARIANT ||--o{ CATALOG_VARIANTATTRIBUTEVALUE : "variant_id"
    CATALOG_ATTRIBUTEVALUE ||--o{ CATALOG_VARIANTATTRIBUTEVALUE : "attribute_value_id"
    CATALOG_PRODUCT ||--o{ CATALOG_PRODUCTIMAGE : "product_id"
    CATALOG_PRODUCTVARIANT ||--o{ CATALOG_PRODUCTIMAGE : "variant_id"
    CATALOG_PRODUCTVARIANT ||--o| INVENTORY_INVENTORY : "variant_id"
    CATALOG_PRODUCTVARIANT ||--o{ INVENTORY_STOCKMOVEMENT : "variant_id"
    ACCOUNTS_USER ||--o{ INVENTORY_STOCKMOVEMENT : "created_by_id"
    ACCOUNTS_USER ||--o{ INVENTORY_RESTOCKNOTIFICATION : "customer_id"
    CATALOG_PRODUCTVARIANT ||--o{ INVENTORY_RESTOCKNOTIFICATION : "variant_id"
    PURCHASING_SUPPLIER ||--o{ INVENTORY_RAWMATERIAL : "supplier_id"
    INVENTORY_RAWMATERIAL ||--o{ INVENTORY_MATERIALMOVEMENT : "material_id"
    ACCOUNTS_USER ||--o{ INVENTORY_MATERIALMOVEMENT : "created_by_id"
    PURCHASING_SUPPLIER ||--o{ PURCHASING_PURCHASE : "supplier_id"
    ACCOUNTS_USER ||--o{ PURCHASING_PURCHASE : "created_by_id"
    PURCHASING_PURCHASE ||--o{ PURCHASING_PURCHASEITEM : "purchase_id"
    CATALOG_PRODUCTVARIANT ||--o{ PURCHASING_PURCHASEITEM : "product_variant_id"
    CATALOG_PRODUCTVARIANT ||--o{ MANUFACTURING_MANUFACTURINGCOST : "product_variant_id"
    ACCOUNTS_USER ||--o{ MANUFACTURING_MANUFACTURINGCOST : "recorded_by_id"
    ACCOUNTS_USER ||--o| CART_CART : "customer_id"
    CART_CART ||--o{ CART_CARTITEM : "cart_id"
    CATALOG_PRODUCTVARIANT ||--o{ CART_CARTITEM : "product_variant_id"
    ACCOUNTS_USER ||--o{ ORDERS_ORDER : "customer_id"
    ORDERS_ORDER ||--o{ ORDERS_ORDERITEM : "order_id"
    CATALOG_PRODUCTVARIANT ||--o{ ORDERS_ORDERITEM : "product_variant_id"
    ORDERS_ORDERITEM ||--o{ ORDERS_RETURNREQUEST : "order_item_id"
    ACCOUNTS_USER ||--o{ ORDERS_RETURNREQUEST : "customer_id"
    CATALOG_CATEGORY ||--o{ CUSTOM_FURNITURE_CUSTOMDESIGN : "category_id"
    CUSTOM_FURNITURE_CUSTOMDESIGN ||--o{ CUSTOM_FURNITURE_CUSTOMDESIGNIMAGE : "design_id"
    ACCOUNTS_USER ||--o{ CUSTOM_FURNITURE_CUSTOMFURNITUREREQUEST : "customer_id"
    CUSTOM_FURNITURE_CUSTOMDESIGN ||--o{ CUSTOM_FURNITURE_CUSTOMFURNITUREREQUEST : "selected_design_id"
    CATALOG_CATEGORY ||--o{ CUSTOM_FURNITURE_CUSTOMFURNITUREREQUEST : "furniture_type_id"
    CUSTOM_FURNITURE_CUSTOMFURNITUREREQUEST ||--o{ CUSTOM_FURNITURE_CUSTOMREQUESTIMAGE : "request_id"
    CUSTOM_FURNITURE_CUSTOMFURNITUREREQUEST ||--o{ CUSTOM_FURNITURE_QUOTATION : "request_id"
    ACCOUNTS_USER ||--o{ CUSTOM_FURNITURE_CUSTOMORDER : "customer_id"
    CUSTOM_FURNITURE_CUSTOMFURNITUREREQUEST ||--o| CUSTOM_FURNITURE_CUSTOMORDER : "request_id"
    CUSTOM_FURNITURE_QUOTATION ||--o| CUSTOM_FURNITURE_CUSTOMORDER : "accepted_quotation_id"
    CATALOG_CATEGORY ||--o{ CUSTOM_FURNITURE_DESIGNART : "category_id"
    CUSTOM_FURNITURE_DESIGNART ||--o{ CUSTOM_FURNITURE_DESIGNARTBOOKING : "design_art_id"
    ACCOUNTS_USER ||--o{ CUSTOM_FURNITURE_DESIGNARTBOOKING : "customer_id"
    ACCOUNTS_USER ||--o{ PAYMENTS_PAYMENT : "customer_id"
    ORDERS_ORDER ||--o{ PAYMENTS_PAYMENT : "ready_made_order_id"
    CUSTOM_FURNITURE_CUSTOMORDER ||--o{ PAYMENTS_PAYMENT : "custom_order_id"
    PAYMENTS_PAYMENT ||--o{ PAYMENTS_PAYMENTATTEMPT : "payment_id"
    ORDERS_ORDER ||--o| DELIVERIES_DELIVERY : "ready_made_order_id"
    CUSTOM_FURNITURE_CUSTOMORDER ||--o| DELIVERIES_DELIVERY : "custom_order_id"
    FINANCE_EXPENSECATEGORY ||--o{ FINANCE_OPERATINGEXPENSE : "category_id"
    ACCOUNTS_USER ||--o{ FINANCE_OPERATINGEXPENSE : "created_by_id"
    ACCOUNTS_USER ||--o{ FINANCE_AUDITLOG : "actor_id"
    ACCOUNTS_USER ||--o{ REVIEWS_REVIEW : "customer_id"
    CATALOG_PRODUCT ||--o{ REVIEWS_REVIEW : "product_id"
```

## 4. Detailed Table Specifications

### 1. Accounts & Customer Addresses (`apps.accounts`)

Custom email-based authentication, Admin/Customer roles, and saved delivery addresses.

#### `accounts_user` (`User`)
> Platform user supporting customers and business admins.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `password` | `CharField(128)` | - | NO | `-` | - |
| `last_login` | `DateTimeField` | - | YES | `-` | - |
| `is_superuser` | `BooleanField` | - | NO | `False` | - |
| `email` | `CharField(254)` | UNIQUE | NO | `-` | - |
| `full_name` | `CharField(150)` | - | NO | `-` | - |
| `phone` | `CharField(30)` | - | NO | `-` | - |
| `role` | `CharField(20)` | - | NO | `User.Role.CUSTOMER` | Choices: [CUSTOMER, ADMIN] |
| `is_active` | `BooleanField` | - | NO | `True` | - |
| `is_staff` | `BooleanField` | - | NO | `False` | - |
| `date_joined` | `DateTimeField` | - | NO | `now()` | - |

#### `accounts_customeraddress` (`CustomerAddress`)
> Saved delivery addresses for customers.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `user_id` | `FK -> accounts_user` | FK, INDEX | NO | `-` | on_delete=CASCADE |
| `label` | `CharField(60)` | - | NO | `'Home'` | - |
| `recipient_name` | `CharField(150)` | - | NO | `-` | - |
| `phone` | `CharField(30)` | - | NO | `-` | - |
| `city` | `CharField(100)` | - | NO | `'Addis Ababa'` | - |
| `sub_city` | `CharField(100)` | - | NO | `-` | - |
| `address_line` | `CharField(255)` | - | NO | `-` | - |
| `notes` | `TextField` | - | NO | `-` | - |
| `is_default` | `BooleanField` | - | NO | `False` | - |
| `created_at` | `DateTimeField` | - | NO | `auto_now_add` | - |

### 2. Furniture Categories, Products & Dynamic Variants (`apps.catalog`)

Self-referencing category hierarchy, ready-made products, dynamic product attributes, SKUs with dimensions, and product gallery images.

#### `catalog_category` (`Category`)
> Hierarchical furniture category using a self-referencing parent foreign key.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `name` | `CharField(120)` | - | NO | `-` | - |
| `description` | `TextField` | - | NO | `-` | - |
| `parent_category_id` | `FK -> catalog_category` | FK, INDEX | YES | `-` | on_delete=PROTECT |
| `image` | `ImageField(100)` | - | YES | `-` | upload_to='categories/' |
| `slug` | `SlugField(140)` | UNIQUE | NO | `-` | - |
| `is_active` | `BooleanField` | - | NO | `True` | - |
| `created_at` | `DateTimeField` | - | NO | `auto_now_add` | - |

**Database Constraints:**
- `uniq_category_name_per_parent` (UniqueConstraint): `UNIQUE (parent_category, name)`

#### `catalog_product` (`Product`)
> Ready-made furniture product record.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `name` | `CharField(200)` | - | NO | `-` | - |
| `category_id` | `FK -> catalog_category` | FK, INDEX | NO | `-` | on_delete=PROTECT |
| `description` | `TextField` | - | NO | `-` | - |
| `slug` | `SlugField(220)` | UNIQUE | NO | `-` | - |
| `product_code` | `CharField(60)` | UNIQUE | NO | `-` | - |
| `sales_type` | `CharField(20)` | - | NO | `Product.SalesType.READY_MADE` | Choices: [READY_MADE] |
| `is_active` | `BooleanField` | - | NO | `True` | - |
| `is_featured` | `BooleanField` | - | NO | `False` | - |
| `created_at` | `DateTimeField` | - | NO | `auto_now_add` | - |
| `updated_at` | `DateTimeField` | - | NO | `auto_now` | - |

#### `catalog_productattribute` (`ProductAttribute`)
> Dynamic attribute definition scoped to a product (e.g., Size, Color, Doors, Shape).

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `product_id` | `FK -> catalog_product` | FK, INDEX | NO | `-` | on_delete=CASCADE |
| `name` | `CharField(80)` | - | NO | `-` | - |
| `is_required` | `BooleanField` | - | NO | `True` | - |

**Database Constraints:**
- `uniq_attribute_per_product` (UniqueConstraint): `UNIQUE (product, name)`

#### `catalog_attributevalue` (`AttributeValue`)
> Allowed value for a ProductAttribute (e.g., Large, Grey, 3-door).

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `attribute_id` | `FK -> catalog_productattribute` | FK, INDEX | NO | `-` | on_delete=CASCADE |
| `value` | `CharField(80)` | - | NO | `-` | - |

**Database Constraints:**
- `uniq_value_per_attribute` (UniqueConstraint): `UNIQUE (attribute, value)`

#### `catalog_productvariant` (`ProductVariant`)
> Sellable SKU representing a concrete attribute combination of a product.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `product_id` | `FK -> catalog_product` | FK, INDEX | NO | `-` | on_delete=CASCADE |
| `sku` | `CharField(80)` | UNIQUE | NO | `-` | - |
| `selling_price` | `DECIMAL(14,2)` | - | NO | `-` | - |
| `width` | `DECIMAL(10,2)` | - | YES | `-` | - |
| `height` | `DECIMAL(10,2)` | - | YES | `-` | - |
| `depth` | `DECIMAL(10,2)` | - | YES | `-` | - |
| `is_active` | `BooleanField` | - | NO | `True` | - |
| `created_at` | `DateTimeField` | - | NO | `auto_now_add` | - |
| `updated_at` | `DateTimeField` | - | NO | `auto_now` | - |

**Database Constraints:**
- `chk_variant_price_non_negative` (CheckConstraint): `CHECK ((AND: ('selling_price__gte', Decimal('0.00'))))`

#### `catalog_variantattributevalue` (`VariantAttributeValue`)
> Join table linking a ProductVariant to its AttributeValues.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `variant_id` | `FK -> catalog_productvariant` | FK, INDEX | NO | `-` | on_delete=CASCADE |
| `attribute_value_id` | `FK -> catalog_attributevalue` | FK, INDEX | NO | `-` | on_delete=PROTECT |

**Database Constraints:**
- `uniq_variant_attribute_value` (UniqueConstraint): `UNIQUE (variant, attribute_value)`

#### `catalog_productimage` (`ProductImage`)
> Product gallery image, optionally scoped to a specific variant.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `product_id` | `FK -> catalog_product` | FK, INDEX | NO | `-` | on_delete=CASCADE |
| `variant_id` | `FK -> catalog_productvariant` | FK, INDEX | YES | `-` | on_delete=SET_NULL |
| `image` | `ImageField(100)` | - | NO | `-` | upload_to='products/' |
| `is_primary` | `BooleanField` | - | NO | `False` | - |
| `display_order` | `PositiveIntegerField` | - | NO | `0` | - |

### 3. Inventory, Stock Movements & Raw Materials (`apps.inventory`)

Live variant stock (on-hand minus reserved), weighted-average unit cost, restock alerts, and workshop raw-material Stock In / Stock Out ledger.

#### `inventory_inventory` (`Inventory`)
> Live variant-level inventory with reservation support and weighted-average unit cost.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `variant_id` | `1:1 -> catalog_productvariant` | 1:1 FK, UNIQUE | NO | `-` | on_delete=CASCADE |
| `quantity_on_hand` | `PositiveIntegerField` | - | NO | `0` | - |
| `quantity_reserved` | `PositiveIntegerField` | - | NO | `0` | - |
| `average_unit_cost` | `DECIMAL(14,2)` | - | NO | `Decimal('0.00')` | - |
| `reorder_level` | `PositiveIntegerField` | - | NO | `2` | - |
| `updated_at` | `DateTimeField` | - | NO | `auto_now` | - |

**Database Constraints:**
- `chk_reserved_lte_on_hand` (CheckConstraint): `CHECK ((AND: ('quantity_reserved__lte', F(quantity_on_hand))))`

#### `inventory_stockmovement` (`StockMovement`)
> Immutable audit trail for all inventory changes.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `variant_id` | `FK -> catalog_productvariant` | FK, INDEX | NO | `-` | on_delete=PROTECT |
| `movement_type` | `CharField(20)` | - | NO | `-` | Choices: [PURCHASE, PRODUCTION, SALE, RETURN, ADJUSTMENT, DAMAGE, RESERVATION, RELEASE] |
| `quantity` | `IntegerField` | - | NO | `-` | - |
| `unit_cost` | `DECIMAL(14,2)` | - | YES | `-` | - |
| `reference` | `CharField(120)` | - | NO | `-` | - |
| `notes` | `TextField` | - | NO | `-` | - |
| `created_by_id` | `FK -> accounts_user` | FK, INDEX | YES | `-` | on_delete=SET_NULL |
| `created_at` | `DateTimeField` | - | NO | `auto_now_add` | - |

#### `inventory_restocknotification` (`RestockNotification`)
> Customer subscription to be notified when an out-of-stock variant is replenished.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `customer_id` | `FK -> accounts_user` | FK, INDEX | YES | `-` | on_delete=CASCADE |
| `email` | `CharField(254)` | - | NO | `-` | - |
| `variant_id` | `FK -> catalog_productvariant` | FK, INDEX | NO | `-` | on_delete=CASCADE |
| `is_notified` | `BooleanField` | - | NO | `False` | - |
| `notified_at` | `DateTimeField` | - | YES | `-` | - |
| `created_at` | `DateTimeField` | - | NO | `auto_now_add` | - |

**Database Constraints:**
- `uniq_pending_restock_alert` (UniqueConstraint): `UNIQUE (variant, email) WHERE (AND: ('is_notified', False))`

#### `inventory_rawmaterial` (`RawMaterial`)
> Workshop raw materials (timber, MDF, foam, fabric, hardware) with stock tracking.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `name` | `CharField(150)` | - | NO | `-` | - |
| `sku` | `CharField(60)` | UNIQUE | NO | `-` | - |
| `unit` | `CharField(20)` | - | NO | `RawMaterial.Unit.PCS` | Choices: [pcs, sqm, meters, liters, kg] |
| `quantity_on_hand` | `DECIMAL(12,2)` | - | NO | `Decimal('0.00')` | - |
| `reorder_level` | `DECIMAL(12,2)` | - | NO | `Decimal('5.00')` | - |
| `unit_cost` | `DECIMAL(14,2)` | - | NO | `Decimal('0.00')` | - |
| `supplier_id` | `FK -> purchasing_supplier` | FK, INDEX | YES | `-` | on_delete=SET_NULL |
| `is_active` | `BooleanField` | - | NO | `True` | - |
| `updated_at` | `DateTimeField` | - | NO | `auto_now` | - |

#### `inventory_materialmovement` (`MaterialMovement`)
> Audit trail for workshop raw material Stock In and Stock Out transactions.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `material_id` | `FK -> inventory_rawmaterial` | FK, INDEX | NO | `-` | on_delete=CASCADE |
| `movement_type` | `CharField(20)` | - | NO | `-` | Choices: [STOCK_IN, STOCK_OUT, DAMAGE, ADJUSTMENT] |
| `quantity` | `DECIMAL(12,2)` | - | NO | `-` | - |
| `unit_cost` | `DECIMAL(14,2)` | - | NO | `Decimal('0.00')` | - |
| `reference` | `CharField(120)` | - | NO | `-` | - |
| `notes` | `TextField` | - | NO | `-` | - |
| `created_by_id` | `FK -> accounts_user` | FK, INDEX | YES | `-` | on_delete=SET_NULL |
| `created_at` | `DateTimeField` | - | NO | `auto_now_add` | - |

### 4. Suppliers & Purchasing (`apps.purchasing`)

External suppliers, purchase orders, and purchase line items updating weighted-average cost on receipt.

#### `purchasing_supplier` (`Supplier`)
> External furniture supplier for purchased ready-made stock.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `name` | `CharField(150)` | - | NO | `-` | - |
| `contact_person` | `CharField(120)` | - | NO | `-` | - |
| `phone` | `CharField(30)` | - | NO | `-` | - |
| `address` | `CharField(255)` | - | NO | `-` | - |
| `email` | `CharField(254)` | - | NO | `-` | - |
| `is_active` | `BooleanField` | - | NO | `True` | - |
| `created_at` | `DateTimeField` | - | NO | `auto_now_add` | - |

#### `purchasing_purchase` (`Purchase`)
> Purchase order from a supplier.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `supplier_id` | `FK -> purchasing_supplier` | FK, INDEX | NO | `-` | on_delete=PROTECT |
| `purchase_number` | `CharField(60)` | UNIQUE | NO | `-` | - |
| `purchase_date` | `DateField` | - | NO | `-` | - |
| `total_amount` | `DECIMAL(14,2)` | - | NO | `Decimal('0.00')` | - |
| `status` | `CharField(20)` | - | NO | `Purchase.Status.DRAFT` | Choices: [DRAFT, ORDERED, RECEIVED, CANCELLED] |
| `notes` | `TextField` | - | NO | `-` | - |
| `created_by_id` | `FK -> accounts_user` | FK, INDEX | YES | `-` | on_delete=SET_NULL |
| `received_at` | `DateTimeField` | - | YES | `-` | - |
| `created_at` | `DateTimeField` | - | NO | `auto_now_add` | - |

#### `purchasing_purchaseitem` (`PurchaseItem`)
> Line item inside a supplier purchase order.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `purchase_id` | `FK -> purchasing_purchase` | FK, INDEX | NO | `-` | on_delete=CASCADE |
| `product_variant_id` | `FK -> catalog_productvariant` | FK, INDEX | NO | `-` | on_delete=PROTECT |
| `quantity` | `PositiveIntegerField` | - | NO | `-` | - |
| `unit_cost` | `DECIMAL(14,2)` | - | NO | `-` | - |
| `total_cost` | `DECIMAL(14,2)` | - | NO | `-` | - |

**Database Constraints:**
- `chk_purchase_item_qty_gte_1` (CheckConstraint): `CHECK ((AND: ('quantity__gte', 1)))`
- `chk_purchase_item_unit_cost_non_neg` (CheckConstraint): `CHECK ((AND: ('unit_cost__gte', Decimal('0.00'))))`

### 5. In-House Manufacturing Costing (`apps.manufacturing`)

Workshop batch production records tracking material, labor, and overhead costs per manufactured variant.

#### `manufacturing_manufacturingcost` (`ManufacturingCost`)
> Workshop manufacturing batch cost for in-house produced furniture variants.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `product_variant_id` | `FK -> catalog_productvariant` | FK, INDEX | NO | `-` | on_delete=PROTECT |
| `batch_number` | `CharField(60)` | UNIQUE | NO | `-` | - |
| `material_cost` | `DECIMAL(14,2)` | - | NO | `Decimal('0.00')` | - |
| `labor_cost` | `DECIMAL(14,2)` | - | NO | `Decimal('0.00')` | - |
| `other_production_cost` | `DECIMAL(14,2)` | - | NO | `Decimal('0.00')` | - |
| `total_production_cost` | `DECIMAL(14,2)` | - | NO | `Decimal('0.00')` | - |
| `quantity_produced` | `PositiveIntegerField` | - | NO | `-` | - |
| `unit_production_cost` | `DECIMAL(14,2)` | - | NO | `Decimal('0.00')` | - |
| `production_date` | `DateField` | - | NO | `-` | - |
| `notes` | `TextField` | - | NO | `-` | - |
| `recorded_by_id` | `FK -> accounts_user` | FK, INDEX | YES | `-` | on_delete=SET_NULL |
| `created_at` | `DateTimeField` | - | NO | `auto_now_add` | - |

**Database Constraints:**
- `chk_mfg_qty_produced_gte_1` (CheckConstraint): `CHECK ((AND: ('quantity_produced__gte', 1)))`

### 6. Shopping Cart (`apps.cart`)

Persistent one-per-customer shopping cart with unique variant rows.

#### `cart_cart` (`Cart`)
> Persistent shopping cart (one per customer).

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `customer_id` | `1:1 -> accounts_user` | 1:1 FK, UNIQUE | NO | `-` | on_delete=CASCADE |
| `created_at` | `DateTimeField` | - | NO | `auto_now_add` | - |
| `updated_at` | `DateTimeField` | - | NO | `auto_now` | - |

#### `cart_cartitem` (`CartItem`)
> Line item in a customer's shopping cart.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `cart_id` | `FK -> cart_cart` | FK, INDEX | NO | `-` | on_delete=CASCADE |
| `product_variant_id` | `FK -> catalog_productvariant` | FK, INDEX | NO | `-` | on_delete=CASCADE |
| `quantity` | `PositiveIntegerField` | - | NO | `1` | - |
| `added_at` | `DateTimeField` | - | NO | `auto_now_add` | - |

**Database Constraints:**
- `uniq_variant_per_cart` (UniqueConstraint): `UNIQUE (cart, product_variant)`
- `chk_cart_item_qty_gte_1` (CheckConstraint): `CHECK ((AND: ('quantity__gte', 1)))`

### 7. Ready-Made Orders & Returns (`apps.orders`)

Checkout orders with address/price/cost snapshots, status lifecycle, and customer return requests.

#### `orders_order` (`Order`)
> Ready-made furniture order placed via cart checkout.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `order_number` | `CharField(60)` | UNIQUE | NO | `-` | - |
| `customer_id` | `FK -> accounts_user` | FK, INDEX | NO | `-` | on_delete=PROTECT |
| `subtotal` | `DECIMAL(14,2)` | - | NO | `Decimal('0.00')` | - |
| `discount` | `DECIMAL(14,2)` | - | NO | `Decimal('0.00')` | - |
| `delivery_fee` | `DECIMAL(14,2)` | - | NO | `Decimal('0.00')` | - |
| `total_amount` | `DECIMAL(14,2)` | - | NO | `Decimal('0.00')` | - |
| `payment_status` | `CharField(20)` | - | NO | `Order.PaymentStatus.PENDING` | Choices: [PENDING, PAID, FAILED, REFUNDED] |
| `order_status` | `CharField(25)` | - | NO | `Order.OrderStatus.PENDING_PAYMENT` | Choices: [PENDING_PAYMENT, CONFIRMED, PROCESSING, READY_FOR_DELIVERY, SHIPPED, DELIVERED, CANCELLED, RETURNED] |
| `delivery_address_snapshot` | `JSONField` | - | NO | `dict()` | - |
| `notes` | `TextField` | - | NO | `-` | - |
| `created_at` | `DateTimeField` | - | NO | `auto_now_add` | - |
| `updated_at` | `DateTimeField` | - | NO | `auto_now` | - |

#### `orders_orderitem` (`OrderItem`)
> Historical snapshot of a purchased ready-made variant inside an Order.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `order_id` | `FK -> orders_order` | FK, INDEX | NO | `-` | on_delete=CASCADE |
| `product_variant_id` | `FK -> catalog_productvariant` | FK, INDEX | NO | `-` | on_delete=PROTECT |
| `product_name_snapshot` | `CharField(200)` | - | NO | `-` | - |
| `variant_snapshot` | `CharField(200)` | - | NO | `-` | - |
| `quantity` | `PositiveIntegerField` | - | NO | `-` | - |
| `unit_selling_price` | `DECIMAL(14,2)` | - | NO | `-` | - |
| `unit_cost_snapshot` | `DECIMAL(14,2)` | - | NO | `Decimal('0.00')` | - |
| `subtotal` | `DECIMAL(14,2)` | - | NO | `-` | - |

**Database Constraints:**
- `chk_order_item_qty_gte_1` (CheckConstraint): `CHECK ((AND: ('quantity__gte', 1)))`

#### `orders_returnrequest` (`ReturnRequest`)
> Customer return request for a delivered ready-made order item.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `order_item_id` | `FK -> orders_orderitem` | FK, INDEX | NO | `-` | on_delete=PROTECT |
| `customer_id` | `FK -> accounts_user` | FK, INDEX | NO | `-` | on_delete=PROTECT |
| `quantity` | `PositiveIntegerField` | - | NO | `-` | - |
| `reason` | `TextField` | - | NO | `-` | - |
| `status` | `CharField(20)` | - | NO | `ReturnRequest.Status.PENDING` | Choices: [PENDING, APPROVED, REJECTED, COMPLETED] |
| `refund_amount` | `DECIMAL(14,2)` | - | NO | `Decimal('0.00')` | - |
| `admin_notes` | `TextField` | - | NO | `-` | - |
| `created_at` | `DateTimeField` | - | NO | `auto_now_add` | - |
| `updated_at` | `DateTimeField` | - | NO | `auto_now` | - |

### 8. Custom Design Gallery, Bookings, Quotations & Design Arts (`apps.custom_furniture`)

Custom design inspirations, quotation-first booking requests, quotations, confirmed custom orders, and international Design Art bookings.

#### `custom_furniture_customdesign` (`CustomDesign`)
> Admin-curated custom furniture design inspiration displayed in the gallery.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `name` | `CharField(200)` | - | NO | `-` | - |
| `category_id` | `FK -> catalog_category` | FK, INDEX | NO | `-` | on_delete=PROTECT |
| `description` | `TextField` | - | NO | `-` | - |
| `cover_image` | `ImageField(100)` | - | YES | `-` | upload_to='custom_designs/' |
| `reference_url` | `CharField(200)` | - | NO | `-` | - |
| `is_active` | `BooleanField` | - | NO | `True` | - |
| `created_at` | `DateTimeField` | - | NO | `auto_now_add` | - |

#### `custom_furniture_customdesignimage` (`CustomDesignImage`)
> Additional gallery images for a CustomDesign.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `design_id` | `FK -> custom_furniture_customdesign` | FK, INDEX | NO | `-` | on_delete=CASCADE |
| `image` | `ImageField(100)` | - | NO | `-` | upload_to='custom_designs/gallery/' |
| `display_order` | `PositiveIntegerField` | - | NO | `0` | - |

#### `custom_furniture_customfurniturerequest` (`CustomFurnitureRequest`)
> Customer custom furniture booking / quotation request (NOT yet a confirmed order).

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `request_number` | `CharField(60)` | UNIQUE | NO | `-` | - |
| `customer_id` | `FK -> accounts_user` | FK, INDEX | NO | `-` | on_delete=PROTECT |
| `selected_design_id` | `FK -> custom_furniture_customdesign` | FK, INDEX | YES | `-` | on_delete=SET_NULL |
| `furniture_type_id` | `FK -> catalog_category` | FK, INDEX | YES | `-` | on_delete=PROTECT |
| `description` | `TextField` | - | NO | `-` | - |
| `preferred_material` | `CharField(120)` | - | NO | `-` | - |
| `preferred_color` | `CharField(80)` | - | NO | `-` | - |
| `width` | `DECIMAL(10,2)` | - | YES | `-` | - |
| `height` | `DECIMAL(10,2)` | - | YES | `-` | - |
| `depth` | `DECIMAL(10,2)` | - | YES | `-` | - |
| `quantity` | `PositiveIntegerField` | - | NO | `1` | - |
| `customer_reference_url` | `CharField(200)` | - | NO | `-` | - |
| `contact_phone` | `CharField(30)` | - | NO | `-` | - |
| `preferred_contact_method` | `CharField(20)` | - | NO | `CustomFurnitureRequest.ContactMethod.PHONE` | Choices: [PHONE, EMAIL, WHATSAPP] |
| `status` | `CharField(20)` | - | NO | `CustomFurnitureRequest.Status.SUBMITTED` | Choices: [SUBMITTED, CONTACTED, QUOTED, ACCEPTED, REJECTED, CANCELLED] |
| `admin_notes` | `TextField` | - | NO | `-` | - |
| `created_at` | `DateTimeField` | - | NO | `auto_now_add` | - |
| `updated_at` | `DateTimeField` | - | NO | `auto_now` | - |

#### `custom_furniture_customrequestimage` (`CustomRequestImage`)
> Reference photos uploaded by the customer with their custom request.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `request_id` | `FK -> custom_furniture_customfurniturerequest` | FK, INDEX | NO | `-` | on_delete=CASCADE |
| `image` | `ImageField(100)` | - | NO | `-` | upload_to='custom_requests/' |
| `uploaded_at` | `DateTimeField` | - | NO | `auto_now_add` | - |

#### `custom_furniture_quotation` (`Quotation`)
> Business quotation prepared by admin for a CustomFurnitureRequest.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `request_id` | `FK -> custom_furniture_customfurniturerequest` | FK, INDEX | NO | `-` | on_delete=CASCADE |
| `quotation_number` | `CharField(60)` | UNIQUE | NO | `-` | - |
| `material_cost` | `DECIMAL(14,2)` | - | NO | `Decimal('0.00')` | - |
| `labor_cost` | `DECIMAL(14,2)` | - | NO | `Decimal('0.00')` | - |
| `other_cost` | `DECIMAL(14,2)` | - | NO | `Decimal('0.00')` | - |
| `delivery_cost` | `DECIMAL(14,2)` | - | NO | `Decimal('0.00')` | - |
| `total_amount` | `DECIMAL(14,2)` | - | NO | `Decimal('0.00')` | - |
| `deposit_amount` | `DECIMAL(14,2)` | - | NO | `Decimal('0.00')` | - |
| `balance_amount` | `DECIMAL(14,2)` | - | NO | `Decimal('0.00')` | - |
| `valid_until` | `DateField` | - | NO | `-` | - |
| `status` | `CharField(20)` | - | NO | `Quotation.Status.DRAFT` | Choices: [DRAFT, SENT, ACCEPTED, REJECTED, EXPIRED, REVISED] |
| `admin_notes` | `TextField` | - | NO | `-` | - |
| `created_at` | `DateTimeField` | - | NO | `auto_now_add` | - |
| `updated_at` | `DateTimeField` | - | NO | `auto_now` | - |

**Database Constraints:**
- `chk_quotation_amounts_non_neg` (CheckConstraint): `CHECK ((AND: ('total_amount__gte', Decimal('0.00')), ('deposit_amount__gte', Decimal('0.00')), ('balance_amount__gte', Decimal('0.00'))))`

#### `custom_furniture_customorder` (`CustomOrder`)
> Confirmed custom furniture order created ONLY after customer accepts a Quotation.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `order_number` | `CharField(60)` | UNIQUE | NO | `-` | - |
| `customer_id` | `FK -> accounts_user` | FK, INDEX | NO | `-` | on_delete=PROTECT |
| `request_id` | `1:1 -> custom_furniture_customfurniturerequest` | 1:1 FK, UNIQUE | NO | `-` | on_delete=PROTECT |
| `accepted_quotation_id` | `1:1 -> custom_furniture_quotation` | 1:1 FK, UNIQUE | NO | `-` | on_delete=PROTECT |
| `total_amount` | `DECIMAL(14,2)` | - | NO | `-` | - |
| `deposit_required` | `DECIMAL(14,2)` | - | NO | `-` | - |
| `deposit_paid` | `DECIMAL(14,2)` | - | NO | `Decimal('0.00')` | - |
| `balance_due` | `DECIMAL(14,2)` | - | NO | `-` | - |
| `production_status` | `CharField(25)` | - | NO | `CustomOrder.ProductionStatus.QUOTATION_ACCEPTED` | Choices: [QUOTATION_ACCEPTED, DEPOSIT_PAID, IN_PRODUCTION, QUALITY_CHECK, READY, DELIVERED, CANCELLED] |
| `delivery_status` | `CharField(20)` | - | NO | `CustomOrder.DeliveryStatus.PENDING` | Choices: [PENDING, SCHEDULED, IN_TRANSIT, DELIVERED] |
| `delivery_address_snapshot` | `JSONField` | - | NO | `dict()` | - |
| `created_at` | `DateTimeField` | - | NO | `auto_now_add` | - |
| `updated_at` | `DateTimeField` | - | NO | `auto_now` | - |

#### `custom_furniture_designart` (`DesignArt`)
> International & curated furniture design art inspirations posted by Admin.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `title` | `CharField(200)` | - | NO | `-` | - |
| `origin_country` | `CharField(100)` | - | NO | `'Italy'` | - |
| `category_id` | `FK -> catalog_category` | FK, INDEX | YES | `-` | on_delete=PROTECT |
| `description` | `TextField` | - | NO | `-` | - |
| `image` | `ImageField(100)` | - | YES | `-` | upload_to='design_arts/' |
| `estimated_price` | `DECIMAL(14,2)` | - | YES | `-` | - |
| `lead_time_days` | `PositiveIntegerField` | - | NO | `21` | - |
| `is_active` | `BooleanField` | - | NO | `True` | - |
| `created_at` | `DateTimeField` | - | NO | `auto_now_add` | - |

#### `custom_furniture_designartbooking` (`DesignArtBooking`)
> Customer booking for an international DesignArt piece, reviewed and accepted by Admin.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `booking_number` | `CharField(60)` | UNIQUE | NO | `-` | - |
| `design_art_id` | `FK -> custom_furniture_designart` | FK, INDEX | NO | `-` | on_delete=PROTECT |
| `customer_id` | `FK -> accounts_user` | FK, INDEX | NO | `-` | on_delete=PROTECT |
| `contact_phone` | `CharField(30)` | - | NO | `-` | - |
| `preferred_color` | `CharField(80)` | - | NO | `-` | - |
| `preferred_material` | `CharField(120)` | - | NO | `-` | - |
| `dimensions_notes` | `CharField(200)` | - | NO | `-` | - |
| `quantity` | `PositiveIntegerField` | - | NO | `1` | - |
| `notes` | `TextField` | - | NO | `-` | - |
| `agreed_price` | `DECIMAL(14,2)` | - | YES | `-` | - |
| `status` | `CharField(20)` | - | NO | `DesignArtBooking.Status.PENDING` | Choices: [PENDING, ACCEPTED, REJECTED, IN_PROGRESS, COMPLETED, CANCELLED] |
| `admin_notes` | `TextField` | - | NO | `-` | - |
| `created_at` | `DateTimeField` | - | NO | `auto_now_add` | - |
| `updated_at` | `DateTimeField` | - | NO | `auto_now` | - |

### 9. Chapa & Multi-Channel Payments (`apps.payments`)

Exclusive payment records (ready-made OR custom order), initialization/verification attempts, and idempotent webhook logs.

#### `payments_payment` (`Payment`)
> Payment record linked exclusively to either a ready-made Order or a CustomOrder.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `customer_id` | `FK -> accounts_user` | FK, INDEX | NO | `-` | on_delete=PROTECT |
| `ready_made_order_id` | `FK -> orders_order` | FK, INDEX | YES | `-` | on_delete=PROTECT |
| `custom_order_id` | `FK -> custom_furniture_customorder` | FK, INDEX | YES | `-` | on_delete=PROTECT |
| `amount` | `DECIMAL(14,2)` | - | NO | `-` | - |
| `currency` | `CharField(10)` | - | NO | `'ETB'` | - |
| `payment_provider` | `CharField(20)` | - | NO | `Payment.Provider.CHAPA` | Choices: [CHAPA, CASH, BANK_TRANSFER] |
| `transaction_reference` | `CharField(120)` | UNIQUE | NO | `-` | - |
| `payment_type` | `CharField(20)` | - | NO | `Payment.PaymentType.FULL` | Choices: [FULL, DEPOSIT, BALANCE] |
| `status` | `CharField(20)` | - | NO | `Payment.Status.PENDING` | Choices: [PENDING, SUCCESS, FAILED, CANCELLED] |
| `checkout_url` | `CharField(200)` | - | NO | `-` | - |
| `paid_at` | `DateTimeField` | - | YES | `-` | - |
| `created_at` | `DateTimeField` | - | NO | `auto_now_add` | - |

**Database Constraints:**
- `chk_payment_exactly_one_order_type` (CheckConstraint): `CHECK ((OR: (AND: ('custom_order__isnull', True), ('ready_made_order__isnull', False)), (AND: ('custom_order__isnull', False), ('ready_made_order__isnull', True))))`
- `chk_payment_amount_positive` (CheckConstraint): `CHECK ((AND: ('amount__gt', Decimal('0.00'))))`

#### `payments_paymentattempt` (`PaymentAttempt`)
> Individual initialization or verification attempt against Chapa.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `payment_id` | `FK -> payments_payment` | FK, INDEX | NO | `-` | on_delete=CASCADE |
| `attempt_reference` | `CharField(120)` | UNIQUE | NO | `-` | - |
| `status` | `CharField(30)` | - | NO | `-` | - |
| `gateway_response` | `JSONField` | - | NO | `dict()` | - |
| `created_at` | `DateTimeField` | - | NO | `auto_now_add` | - |

#### `payments_paymentwebhookevent` (`PaymentWebhookEvent`)
> Idempotent log of incoming Chapa webhook events.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `event_reference` | `CharField(160)` | UNIQUE | NO | `-` | - |
| `payload` | `JSONField` | - | NO | `dict()` | - |
| `processed` | `BooleanField` | - | NO | `False` | - |
| `received_at` | `DateTimeField` | - | NO | `auto_now_add` | - |

### 10. Delivery & Installation Tracking (`apps.deliveries`)

Exclusive delivery and installation scheduling linked to either a ready-made order or a custom order.

#### `deliveries_delivery` (`Delivery`)
> Delivery and installation tracking for either a ready-made Order or a CustomOrder.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `ready_made_order_id` | `1:1 -> orders_order` | 1:1 FK, UNIQUE | YES | `-` | on_delete=CASCADE |
| `custom_order_id` | `1:1 -> custom_furniture_customorder` | 1:1 FK, UNIQUE | YES | `-` | on_delete=CASCADE |
| `delivery_status` | `CharField(20)` | - | NO | `Delivery.Status.PENDING` | Choices: [PENDING, SCHEDULED, IN_TRANSIT, DELIVERED, FAILED] |
| `tracking_reference` | `CharField(80)` | UNIQUE | NO | `-` | - |
| `driver_name` | `CharField(120)` | - | NO | `-` | - |
| `driver_phone` | `CharField(30)` | - | NO | `-` | - |
| `scheduled_date` | `DateField` | - | YES | `-` | - |
| `delivered_at` | `DateTimeField` | - | YES | `-` | - |
| `installation_notes` | `TextField` | - | NO | `-` | - |
| `created_at` | `DateTimeField` | - | NO | `auto_now_add` | - |
| `updated_at` | `DateTimeField` | - | NO | `auto_now` | - |

**Database Constraints:**
- `chk_delivery_exactly_one_order_type` (CheckConstraint): `CHECK ((OR: (AND: ('custom_order__isnull', True), ('ready_made_order__isnull', False)), (AND: ('custom_order__isnull', False), ('ready_made_order__isnull', True))))`

### 11. Operating Expenses, Rent & Audit Logs (`apps.finance`)

Recurring showroom/workshop rent, utilities, operating expenses, and admin audit trail.

#### `finance_expensecategory` (`ExpenseCategory`)
> Categories for operating expenses (e.g., Showroom Rent, Workshop Rent, Electricity).

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `name` | `CharField(120)` | UNIQUE | NO | `-` | - |
| `description` | `TextField` | - | NO | `-` | - |
| `is_active` | `BooleanField` | - | NO | `True` | - |

#### `finance_operatingexpense` (`OperatingExpense`)
> Business operating expenses including recurring rent and utilities.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `category_id` | `FK -> finance_expensecategory` | FK, INDEX | NO | `-` | on_delete=PROTECT |
| `description` | `CharField(255)` | - | NO | `-` | - |
| `amount` | `DECIMAL(14,2)` | - | NO | `-` | - |
| `expense_date` | `DateField` | - | NO | `-` | - |
| `frequency` | `CharField(20)` | - | NO | `OperatingExpense.Frequency.ONE_TIME` | Choices: [ONE_TIME, MONTHLY, YEARLY] |
| `start_date` | `DateField` | - | NO | `-` | - |
| `end_date` | `DateField` | - | YES | `-` | - |
| `is_active` | `BooleanField` | - | NO | `True` | - |
| `created_by_id` | `FK -> accounts_user` | FK, INDEX | YES | `-` | on_delete=SET_NULL |
| `created_at` | `DateTimeField` | - | NO | `auto_now_add` | - |

**Database Constraints:**
- `chk_expense_amount_positive` (CheckConstraint): `CHECK ((AND: ('amount__gt', Decimal('0.00'))))`

#### `finance_auditlog` (`AuditLog`)
> Audit trail for administrative actions across business modules.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `actor_id` | `FK -> accounts_user` | FK, INDEX | YES | `-` | on_delete=SET_NULL |
| `action` | `CharField(100)` | - | NO | `-` | - |
| `model_name` | `CharField(100)` | - | NO | `-` | - |
| `object_id` | `CharField(64)` | - | NO | `-` | - |
| `changes` | `JSONField` | - | NO | `dict()` | - |
| `created_at` | `DateTimeField` | - | NO | `auto_now_add` | - |

### 12. Verified Customer Reviews (`apps.reviews`)

1–5 star product reviews restricted to verified purchasers.

#### `reviews_review` (`Review`)
> Customer product review restricted to verified purchasers with 1-5 rating.

| Column | Type | Keys / Flags | Nullable | Default | Choices & Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `id` | `BIGSERIAL / BigAutoField` | PK | NO | `-` | - |
| `customer_id` | `FK -> accounts_user` | FK, INDEX | NO | `-` | on_delete=CASCADE |
| `product_id` | `FK -> catalog_product` | FK, INDEX | NO | `-` | on_delete=CASCADE |
| `rating` | `PositiveSmallIntegerField` | - | NO | `-` | - |
| `comment` | `TextField` | - | NO | `-` | - |
| `is_verified_purchase` | `BooleanField` | - | NO | `True` | - |
| `created_at` | `DateTimeField` | - | NO | `auto_now_add` | - |
| `updated_at` | `DateTimeField` | - | NO | `auto_now` | - |

**Database Constraints:**
- `uniq_review_per_customer_product` (UniqueConstraint): `UNIQUE (customer, product)`
- `chk_review_rating_1_to_5` (CheckConstraint): `CHECK ((AND: ('rating__gte', 1), ('rating__lte', 5)))`
