-- LifeWithin Lens star schema
-- M1: organisation, reference data and dictionaries. Facts arrive from M2.

CREATE TABLE dim_entity (
    entity_code                    VARCHAR PRIMARY KEY,
    legal_name                     VARCHAR NOT NULL,
    country_code                   VARCHAR NOT NULL,
    country_name                   VARCHAR NOT NULL,
    city                           VARCHAR NOT NULL,
    functional_currency            VARCHAR NOT NULL,
    depth                          VARCHAR NOT NULL CHECK (depth IN ('full', 'summary')),
    product_sales_fy2025_eur_m     DOUBLE  NOT NULL,
    services_income_fy2025_eur_m   DOUBLE  NOT NULL,
    headcount_fy2025               INTEGER NOT NULL,
    served_by_maia_since           DATE    NOT NULL,
    lat                            DOUBLE  NOT NULL,
    lon                            DOUBLE  NOT NULL
);

CREATE TABLE dim_site (
    site_code         VARCHAR PRIMARY KEY,
    entity_code       VARCHAR NOT NULL REFERENCES dim_entity (entity_code),
    name_en           VARCHAR NOT NULL,
    name_pt           VARCHAR NOT NULL,
    site_type         VARCHAR NOT NULL,
    municipality      VARCHAR NOT NULL,
    district          VARCHAR NOT NULL,
    opened            DATE    NOT NULL,
    lat               DOUBLE  NOT NULL,
    lon               DOUBLE  NOT NULL,
    floors            INTEGER NOT NULL,
    floor_width_m     DOUBLE  NOT NULL,
    floor_depth_m     DOUBLE  NOT NULL,
    headcount_target  INTEGER NOT NULL
);

CREATE TABLE dim_map_point (
    point_code   VARCHAR PRIMARY KEY,
    point_type   VARCHAR NOT NULL,
    name_en      VARCHAR NOT NULL,
    name_pt      VARCHAR NOT NULL,
    region_code  VARCHAR NOT NULL,
    lat          DOUBLE  NOT NULL,
    lon          DOUBLE  NOT NULL
);

CREATE TABLE dim_grade (
    grade           VARCHAR PRIMARY KEY,
    grade_order     INTEGER NOT NULL,
    band_en         VARCHAR NOT NULL,
    band_pt         VARCHAR NOT NULL,
    min_annual_eur  INTEGER NOT NULL,
    max_annual_eur  INTEGER NOT NULL
);

CREATE TABLE dim_role (
    role_code         VARCHAR PRIMARY KEY,
    track             VARCHAR NOT NULL,
    level_order       INTEGER NOT NULL,
    is_lead           INTEGER NOT NULL,
    title_pattern_en  VARCHAR NOT NULL,
    title_pattern_pt  VARCHAR NOT NULL,
    grade             VARCHAR NOT NULL REFERENCES dim_grade (grade)
);

CREATE TABLE dim_room (
    room_code        VARCHAR PRIMARY KEY,
    site_code        VARCHAR NOT NULL REFERENCES dim_site (site_code),
    floor            INTEGER NOT NULL,
    name_en          VARCHAR NOT NULL,
    name_pt          VARCHAR NOT NULL,
    area             VARCHAR NOT NULL CHECK (area IN ('head_office', 'services_centre', 'logistics')),
    space_type       VARCHAR NOT NULL CHECK (space_type IN ('office', 'warehouse')),
    x                DOUBLE  NOT NULL,
    y                DOUBLE  NOT NULL,
    w                DOUBLE  NOT NULL,
    h                DOUBLE  NOT NULL,
    head_role        VARCHAR NOT NULL REFERENCES dim_role (role_code),
    head_title_en    VARCHAR NOT NULL,
    head_title_pt    VARCHAR NOT NULL,
    reports_to_room  VARCHAR            -- checked in checks.sql (self reference)
);

CREATE TABLE dim_team (
    team_code       VARCHAR PRIMARY KEY,
    room_code       VARCHAR NOT NULL REFERENCES dim_room (room_code),
    name_en         VARCHAR NOT NULL,
    name_pt         VARCHAR NOT NULL,
    role_noun_en    VARCHAR NOT NULL,
    role_noun_pt    VARCHAR NOT NULL,
    headcount       INTEGER NOT NULL,
    family          VARCHAR NOT NULL,
    track           VARCHAR NOT NULL CHECK (track IN ('office', 'warehouse', 'leadership')),
    shift_pattern   VARCHAR NOT NULL CHECK (shift_pattern IN ('office', 'day', '2shift', '3shift')),
    delivery_model  VARCHAR NOT NULL CHECK (delivery_model IN ('retained', 'services_centre', 'logistics')),
    scope           VARCHAR NOT NULL,
    desk_countries  VARCHAR NOT NULL,
    is_home_team    INTEGER NOT NULL
);

CREATE TABLE dim_metric (
    metric_code    VARCHAR PRIMARY KEY,
    family         VARCHAR NOT NULL,
    name_en        VARCHAR NOT NULL,
    name_pt        VARCHAR NOT NULL,
    definition_en  VARCHAR NOT NULL,
    unit           VARCHAR NOT NULL,
    direction      VARCHAR NOT NULL CHECK (direction IN ('higher', 'lower')),
    target         DOUBLE  NOT NULL,
    red_threshold  DOUBLE  NOT NULL,
    headline       INTEGER NOT NULL,
    decimals       INTEGER NOT NULL
);

CREATE TABLE map_metric_override (
    team_code      VARCHAR NOT NULL REFERENCES dim_team (team_code),
    metric_code    VARCHAR NOT NULL REFERENCES dim_metric (metric_code),
    target         DOUBLE  NOT NULL,
    red_threshold  DOUBLE  NOT NULL,
    reason_en      VARCHAR NOT NULL,
    PRIMARY KEY (team_code, metric_code)
);

CREATE TABLE dim_work_type (
    work_type_code   VARCHAR PRIMARY KEY,
    family           VARCHAR NOT NULL,
    name_en          VARCHAR NOT NULL,
    name_pt          VARCHAR NOT NULL,
    unit_en          VARCHAR NOT NULL,
    std_min_simple   DOUBLE  NOT NULL,
    std_min_medium   DOUBLE  NOT NULL,
    std_min_complex  DOUBLE  NOT NULL,
    mix_simple       DOUBLE  NOT NULL,
    mix_medium       DOUBLE  NOT NULL,
    mix_complex      DOUBLE  NOT NULL
);

CREATE TABLE dim_fpa_line (
    line_code      VARCHAR PRIMARY KEY,
    name_en        VARCHAR NOT NULL,
    name_pt        VARCHAR NOT NULL,
    parent_code    VARCHAR,             -- checked in checks.sql (self reference)
    statement      VARCHAR NOT NULL CHECK (statement IN ('PL', 'BS')),
    sort_order     INTEGER NOT NULL,
    is_calculated  INTEGER NOT NULL,
    sign           INTEGER NOT NULL
);

CREATE TABLE dim_account (
    account_code    VARCHAR PRIMARY KEY,
    name_pt         VARCHAR NOT NULL,
    name_en         VARCHAR NOT NULL,
    snc_class       INTEGER NOT NULL,
    statement       VARCHAR NOT NULL CHECK (statement IN ('PL', 'BS', 'MGMT')),
    fpa_line        VARCHAR NOT NULL REFERENCES dim_fpa_line (line_code),
    normal_balance  VARCHAR NOT NULL CHECK (normal_balance IN ('D', 'C')),
    control_type    VARCHAR
);

CREATE TABLE dim_gbs_service (
    service_code     VARCHAR PRIMARY KEY,
    team_code        VARCHAR NOT NULL REFERENCES dim_team (team_code),
    process          VARCHAR NOT NULL,
    name_en          VARCHAR NOT NULL,
    name_pt          VARCHAR NOT NULL,
    driver_en        VARCHAR NOT NULL,
    driver_pt        VARCHAR NOT NULL,
    unit_rate_eur    DOUBLE  NOT NULL,
    ic_markup_pct    DOUBLE  NOT NULL,
    sla_metric_code  VARCHAR NOT NULL REFERENCES dim_metric (metric_code),
    entity_scope     VARCHAR NOT NULL CHECK (entity_scope IN ('all', 'south', 'north')),
    driver_kind      VARCHAR NOT NULL CHECK (driver_kind IN ('flat', 'per_entity', 'per_headcount', 'volume', 'team_hours')),
    qty_factor       DOUBLE  NOT NULL
);

CREATE TABLE ref_seasonality (
    month              INTEGER PRIMARY KEY,
    rev_public         DOUBLE  NOT NULL,
    rev_private        DOUBLE  NOT NULL,
    rev_academic       DOUBLE  NOT NULL,
    rev_export         DOUBLE  NOT NULL,
    warehouse_volume   DOUBLE  NOT NULL,
    services_volume    DOUBLE  NOT NULL,
    absence_factor     DOUBLE  NOT NULL,
    allowance_month    INTEGER NOT NULL,
    note_en            VARCHAR
);

CREATE TABLE ref_storyline (
    story_id        VARCHAR PRIMARY KEY,
    fiscal_year     INTEGER NOT NULL,
    title_en        VARCHAR NOT NULL,
    title_pt        VARCHAR NOT NULL,
    polarity        VARCHAR NOT NULL CHECK (polarity IN ('good', 'bad', 'mixed')),
    cause_layer     VARCHAR NOT NULL,
    team_codes      VARCHAR NOT NULL,
    start_month     VARCHAR NOT NULL,
    peak_from       VARCHAR NOT NULL,
    peak_to         VARCHAR NOT NULL,
    end_month       VARCHAR NOT NULL,
    primary_metric  VARCHAR,
    baseline_value  DOUBLE  NOT NULL,
    peak_value      DOUBLE  NOT NULL,
    end_value       DOUBLE  NOT NULL,
    narrative_en    VARCHAR NOT NULL
);

CREATE TABLE dim_date (
    date                  DATE    PRIMARY KEY,
    year                  INTEGER NOT NULL,
    quarter               INTEGER NOT NULL,
    month                 INTEGER NOT NULL,
    period                VARCHAR NOT NULL,
    semester              VARCHAR NOT NULL,
    iso_week              INTEGER NOT NULL,
    weekday               INTEGER NOT NULL,
    is_weekend            INTEGER NOT NULL,
    is_holiday            INTEGER NOT NULL,
    holiday_name          VARCHAR,
    is_working_day        INTEGER NOT NULL,
    working_day_of_month  INTEGER,
    working_days_in_month INTEGER NOT NULL
);

CREATE TABLE dim_cost_centre (
    cc_code         VARCHAR PRIMARY KEY,
    name_en         VARCHAR NOT NULL,
    name_pt         VARCHAR NOT NULL,
    cc_level        VARCHAR NOT NULL CHECK (cc_level IN ('entity', 'site', 'room', 'team')),
    parent_cc       VARCHAR,
    entity_code     VARCHAR NOT NULL REFERENCES dim_entity (entity_code),
    site_code       VARCHAR,
    room_code       VARCHAR,
    team_code       VARCHAR,
    delivery_model  VARCHAR
);

CREATE TABLE dim_seat (
    seat_id    VARCHAR PRIMARY KEY,
    site_code  VARCHAR NOT NULL REFERENCES dim_site (site_code),
    room_code  VARCHAR NOT NULL REFERENCES dim_room (room_code),
    team_code  VARCHAR NOT NULL REFERENCES dim_team (team_code),
    floor      INTEGER NOT NULL,
    x          DOUBLE  NOT NULL,
    y          DOUBLE  NOT NULL,
    kind       VARCHAR NOT NULL CHECK (kind IN ('desk', 'station'))
);

CREATE TABLE dim_employee (
    employee_id        VARCHAR PRIMARY KEY,
    first_name         VARCHAR NOT NULL,
    last_name          VARCHAR NOT NULL,
    display_name       VARCHAR NOT NULL,
    nationality        VARCHAR NOT NULL,
    languages          VARCHAR NOT NULL,
    site_code          VARCHAR NOT NULL REFERENCES dim_site (site_code),
    room_code          VARCHAR NOT NULL REFERENCES dim_room (room_code),
    team_code          VARCHAR NOT NULL REFERENCES dim_team (team_code),
    role_code          VARCHAR NOT NULL REFERENCES dim_role (role_code),
    grade              VARCHAR NOT NULL REFERENCES dim_grade (grade),
    title_en           VARCHAR NOT NULL,
    title_pt           VARCHAR NOT NULL,
    is_room_head       INTEGER NOT NULL,
    is_team_lead       INTEGER NOT NULL,
    manager_id         VARCHAR REFERENCES dim_employee (employee_id),
    reports_off_stage  VARCHAR,
    org_level          INTEGER NOT NULL,
    status             VARCHAR NOT NULL CHECK (status IN ('active', 'leaver')),
    hire_date          DATE    NOT NULL,
    leave_date         DATE,
    leave_reason       VARCHAR,
    worker_type        VARCHAR NOT NULL CHECK (worker_type IN ('employee', 'agency')),
    contract_type      VARCHAR NOT NULL CHECK (contract_type IN ('permanent', 'fixed_term', 'agency')),
    shift              VARCHAR NOT NULL CHECK (shift IN ('day', 'morning', 'afternoon', 'night')),
    fte                DOUBLE  NOT NULL,
    base_salary_eur    INTEGER NOT NULL,   -- demo mode only once exported to the app (D-010)
    seat_id            VARCHAR REFERENCES dim_seat (seat_id),
    history_tag        VARCHAR
);

-- ============================================================================ M2
-- Reference data

CREATE TABLE dim_product_category (
    category_code         VARCHAR PRIMARY KEY,
    name_en               VARCHAR NOT NULL,
    name_pt               VARCHAR NOT NULL,
    product_group         VARCHAR NOT NULL,
    sales_account         VARCHAR NOT NULL REFERENCES dim_account (account_code),
    inventory_account     VARCHAR NOT NULL REFERENCES dim_account (account_code),
    storage               VARCHAR NOT NULL CHECK (storage IN ('ambient', 'cold', 'frozen')),
    hs_code               VARCHAR NOT NULL,
    duty_rate_pct         DOUBLE  NOT NULL,
    duty_suspended_until  DATE,
    origin_us             DOUBLE  NOT NULL,
    origin_cn             DOUBLE  NOT NULL,
    origin_eu             DOUBLE  NOT NULL,
    gross_margin_pct      DOUBLE  NOT NULL,
    avg_line_value_eur    DOUBLE  NOT NULL,
    kg_per_line           DOUBLE  NOT NULL,
    mix_pub               DOUBLE  NOT NULL,
    mix_prv               DOUBLE  NOT NULL,
    mix_aca               DOUBLE  NOT NULL,
    mix_exp               DOUBLE  NOT NULL
);

CREATE TABLE dim_customer_segment (
    segment_code              VARCHAR PRIMARY KEY,
    name_en                   VARCHAR NOT NULL,
    name_pt                   VARCHAR NOT NULL,
    revenue_share_fy2025      DOUBLE  NOT NULL,
    customers                 INTEGER NOT NULL,
    payment_terms_days        INTEGER NOT NULL,
    base_payment_delay_days   DOUBLE  NOT NULL,
    avg_order_value_eur       DOUBLE  NOT NULL,
    share_edi                 DOUBLE  NOT NULL,
    share_portal              DOUBLE  NOT NULL,
    receivable_account        VARCHAR NOT NULL REFERENCES dim_account (account_code),
    growth_fy2026_pct         DOUBLE  NOT NULL
);

CREATE TABLE ref_customer_region (
    region_code     VARCHAR PRIMARY KEY REFERENCES dim_map_point (point_code),
    segment_scope   VARCHAR NOT NULL,
    weight          DOUBLE  NOT NULL,
    transit_days    INTEGER NOT NULL,
    delivery_mode   VARCHAR NOT NULL
);

CREATE TABLE ref_fx_rate (
    period        VARCHAR NOT NULL,
    currency      VARCHAR NOT NULL,
    actual_rate   DOUBLE  NOT NULL,
    budget_rate   DOUBLE  NOT NULL,
    note_en       VARCHAR,
    PRIMARY KEY (period, currency)
);

CREATE TABLE dim_course (
    course_code         VARCHAR PRIMARY KEY,
    name_en             VARCHAR NOT NULL,
    name_pt             VARCHAR NOT NULL,
    category            VARCHAR NOT NULL,
    audience_type       VARCHAR NOT NULL,
    audience_list       VARCHAR,
    hours               DOUBLE  NOT NULL,
    recurrence_months   INTEGER NOT NULL,
    delivery            VARCHAR NOT NULL,
    available_from      DATE    NOT NULL
);

CREATE TABLE dim_skill (
    skill_code      VARCHAR PRIMARY KEY,
    name_en         VARCHAR NOT NULL,
    name_pt         VARCHAR NOT NULL,
    skill_group     VARCHAR NOT NULL,
    audience_type   VARCHAR NOT NULL,
    audience_list   VARCHAR
);

CREATE TABLE dim_carrier (
    carrier_code        VARCHAR PRIMARY KEY,
    carrier_name        VARCHAR NOT NULL,
    carrier_type        VARCHAR NOT NULL,
    modes               VARCHAR NOT NULL,
    lanes               VARCHAR NOT NULL,
    rate_basis          VARCHAR NOT NULL,
    base_rate_eur       DOUBLE  NOT NULL,
    on_time_base_pct    DOUBLE  NOT NULL,
    payment_terms_days  INTEGER NOT NULL
);

CREATE TABLE dim_logistics_service (
    service_code     VARCHAR PRIMARY KEY,
    team_code        VARCHAR NOT NULL REFERENCES dim_team (team_code),
    name_en          VARCHAR NOT NULL,
    name_pt          VARCHAR NOT NULL,
    driver_en        VARCHAR NOT NULL,
    driver_pt        VARCHAR NOT NULL,
    unit_rate_eur    DOUBLE  NOT NULL,
    customer_entity  VARCHAR NOT NULL REFERENCES dim_entity (entity_code)
);

-- Generated masters

CREATE TABLE dim_customer (
    customer_id          VARCHAR PRIMARY KEY,
    name_en              VARCHAR NOT NULL,
    name_pt              VARCHAR NOT NULL,
    segment_code         VARCHAR NOT NULL REFERENCES dim_customer_segment (segment_code),
    region_code          VARCHAR NOT NULL REFERENCES ref_customer_region (region_code),
    country_code         VARCHAR NOT NULL,
    channel              VARCHAR NOT NULL CHECK (channel IN ('edi', 'portal', 'email')),
    payment_terms_days   INTEGER NOT NULL,
    account_manager_id   VARCHAR NOT NULL REFERENCES dim_employee (employee_id),
    account_team         VARCHAR NOT NULL REFERENCES dim_team (team_code),
    active_from          DATE    NOT NULL,
    active_to            DATE
);

CREATE TABLE dim_supplier (
    supplier_code        VARCHAR PRIMARY KEY,
    supplier_name        VARCHAR NOT NULL,
    supplier_type        VARCHAR NOT NULL,
    country_code         VARCHAR NOT NULL,
    origin_zone          VARCHAR NOT NULL,
    currency             VARCHAR NOT NULL,
    product_group        VARCHAR,
    payment_terms_days   INTEGER NOT NULL,
    early_discount_pct   DOUBLE  NOT NULL,
    onboarded_date       DATE    NOT NULL,
    account_code         VARCHAR,
    cost_centre_team     VARCHAR
);

-- People facts

CREATE TABLE fact_attendance_month (
    employee_id    VARCHAR NOT NULL REFERENCES dim_employee (employee_id),
    period         VARCHAR NOT NULL,
    team_code      VARCHAR NOT NULL REFERENCES dim_team (team_code),
    working_days   INTEGER NOT NULL,
    contracted_h   DOUBLE  NOT NULL,
    vacation_h     DOUBLE  NOT NULL,
    absence_h      DOUBLE  NOT NULL,
    overtime_h     DOUBLE  NOT NULL,
    training_h     DOUBLE  NOT NULL,
    worked_h       DOUBLE  NOT NULL,
    productive_h   DOUBLE  NOT NULL,
    PRIMARY KEY (employee_id, period)
);

CREATE TABLE fact_work_month (
    employee_id     VARCHAR NOT NULL REFERENCES dim_employee (employee_id),
    period          VARCHAR NOT NULL,
    team_code       VARCHAR NOT NULL REFERENCES dim_team (team_code),
    work_type_code  VARCHAR NOT NULL REFERENCES dim_work_type (work_type_code),
    complexity      VARCHAR NOT NULL CHECK (complexity IN ('simple', 'medium', 'complex')),
    items           INTEGER NOT NULL,
    earned_min      DOUBLE  NOT NULL,
    worked_min      DOUBLE  NOT NULL,
    rework_items    INTEGER NOT NULL,
    PRIMARY KEY (employee_id, period, complexity)
);

CREATE TABLE fact_training (
    employee_id    VARCHAR NOT NULL REFERENCES dim_employee (employee_id),
    course_code    VARCHAR NOT NULL REFERENCES dim_course (course_code),
    session_date   DATE    NOT NULL,
    period         VARCHAR NOT NULL,
    hours          DOUBLE  NOT NULL,
    status         VARCHAR NOT NULL CHECK (status IN ('completed', 'no_show'))
);

CREATE TABLE fact_evaluation (
    employee_id          VARCHAR NOT NULL REFERENCES dim_employee (employee_id),
    semester             VARCHAR NOT NULL,
    team_code            VARCHAR NOT NULL REFERENCES dim_team (team_code),
    rated                INTEGER NOT NULL,
    objectives_score     DOUBLE,
    competencies_score   DOUBLE,
    overall_rating       INTEGER CHECK (overall_rating BETWEEN 1 AND 5),
    potential            VARCHAR,
    calibration_group    VARCHAR NOT NULL,
    productivity_index   DOUBLE,
    ftr_pct              DOUBLE,
    complex_share_pct    DOUBLE,
    PRIMARY KEY (employee_id, semester)
);

CREATE TABLE fact_skill_semester (
    employee_id   VARCHAR NOT NULL REFERENCES dim_employee (employee_id),
    semester      VARCHAR NOT NULL,
    skill_code    VARCHAR NOT NULL REFERENCES dim_skill (skill_code),
    level         INTEGER NOT NULL CHECK (level BETWEEN 1 AND 4),
    PRIMARY KEY (employee_id, semester, skill_code)
);

-- Business facts (PT01)

CREATE TABLE fact_sales_month (
    period               VARCHAR NOT NULL,
    customer_id          VARCHAR NOT NULL REFERENCES dim_customer (customer_id),
    segment_code         VARCHAR NOT NULL REFERENCES dim_customer_segment (segment_code),
    category_code        VARCHAR NOT NULL REFERENCES dim_product_category (category_code),
    lines                INTEGER NOT NULL,
    gross_eur            DOUBLE  NOT NULL,
    discount_eur         DOUBLE  NOT NULL,
    net_eur              DOUBLE  NOT NULL,
    price_index          DOUBLE  NOT NULL,
    purchase_cost_eur    DOUBLE  NOT NULL,
    duty_eur             DOUBLE  NOT NULL,
    inbound_freight_eur  DOUBLE  NOT NULL,
    cogs_eur             DOUBLE  NOT NULL,
    std_cogs_eur         DOUBLE  NOT NULL,
    PRIMARY KEY (period, customer_id, category_code)
);

CREATE TABLE fact_shipment (
    shipment_id          VARCHAR PRIMARY KEY,
    direction            VARCHAR NOT NULL CHECK (direction IN ('inbound', 'outbound')),
    trade_flow           VARCHAR NOT NULL CHECK (trade_flow IN ('import', 'intra_eu_arrival', 'domestic', 'islands', 'export', 'intra_eu_dispatch')),
    mode                 VARCHAR NOT NULL CHECK (mode IN ('road', 'sea', 'air')),
    carrier_code         VARCHAR NOT NULL REFERENCES dim_carrier (carrier_code),
    origin               VARCHAR NOT NULL,
    destination          VARCHAR NOT NULL,
    category_code        VARCHAR REFERENCES dim_product_category (category_code),
    owner_entity         VARCHAR NOT NULL REFERENCES dim_entity (entity_code),
    departure_date       DATE    NOT NULL,
    arrival_date         DATE    NOT NULL,
    completed_date       TIMESTAMP,
    orders_count         INTEGER NOT NULL,
    on_time_orders       INTEGER,
    lines                INTEGER NOT NULL,
    pallets              INTEGER NOT NULL,
    weight_kg            DOUBLE  NOT NULL,
    clearance_hours      DOUBLE,
    inspected            INTEGER NOT NULL,
    held_for_docs        INTEGER NOT NULL,
    customs_value_eur    DOUBLE  NOT NULL,
    duty_eur             DOUBLE  NOT NULL,
    import_vat_eur       DOUBLE  NOT NULL,
    broker_fee_eur       DOUBLE  NOT NULL,
    demurrage_eur        DOUBLE  NOT NULL,
    freight_eur          DOUBLE  NOT NULL,
    declaration_id       VARCHAR,
    proof_of_exit_date   DATE,
    supplier_code        VARCHAR REFERENCES dim_supplier (supplier_code)
);

CREATE TABLE fact_order (
    order_id        VARCHAR PRIMARY KEY,
    customer_id     VARCHAR NOT NULL REFERENCES dim_customer (customer_id),
    segment_code    VARCHAR NOT NULL REFERENCES dim_customer_segment (segment_code),
    region_code     VARCHAR NOT NULL REFERENCES ref_customer_region (region_code),
    order_date      DATE    NOT NULL,
    channel         VARCHAR NOT NULL,
    lines           INTEGER NOT NULL,
    net_eur         DOUBLE  NOT NULL,
    cold_chain      INTEGER NOT NULL,
    ship_date       DATE    NOT NULL,
    promised_date   DATE    NOT NULL,
    delivered_date  DATE    NOT NULL,
    on_time         INTEGER NOT NULL,
    shipment_id     VARCHAR REFERENCES fact_shipment (shipment_id),
    status          VARCHAR NOT NULL CHECK (status IN ('shipped', 'open'))
);

CREATE TABLE fact_ar_invoice (
    invoice_id       VARCHAR PRIMARY KEY,
    order_id         VARCHAR REFERENCES fact_order (order_id),   -- NULL for invoices open at 31 December 2024
    customer_id      VARCHAR NOT NULL REFERENCES dim_customer (customer_id),
    segment_code     VARCHAR NOT NULL REFERENCES dim_customer_segment (segment_code),
    invoice_date     DATE    NOT NULL,
    due_date         DATE    NOT NULL,
    net_eur          DOUBLE  NOT NULL,
    vat_eur          DOUBLE  NOT NULL,
    gross_eur        DOUBLE  NOT NULL,
    paid_date        DATE,
    disputed         INTEGER NOT NULL,
    dispute_reason   VARCHAR,
    settlement_tag   VARCHAR
);

CREATE TABLE fact_inventory_month (
    period                 VARCHAR NOT NULL,
    category_code          VARCHAR NOT NULL REFERENCES dim_product_category (category_code),
    opening_eur            DOUBLE  NOT NULL,
    purchases_eur          DOUBLE  NOT NULL,
    cogs_eur               DOUBLE  NOT NULL,
    write_off_eur          DOUBLE  NOT NULL,
    closing_eur            DOUBLE  NOT NULL,
    dio_days               DOUBLE  NOT NULL,
    goods_value_eur        DOUBLE  NOT NULL,
    duty_component_eur     DOUBLE  NOT NULL,
    freight_component_eur  DOUBLE  NOT NULL,
    PRIMARY KEY (period, category_code)
);

CREATE TABLE fact_ap_invoice (
    ap_invoice_id            VARCHAR PRIMARY KEY,
    supplier_code            VARCHAR NOT NULL REFERENCES dim_supplier (supplier_code),
    invoice_type             VARCHAR NOT NULL CHECK (invoice_type IN ('goods', 'freight_in', 'freight_out', 'services')),
    category_code            VARCHAR REFERENCES dim_product_category (category_code),
    account_code             VARCHAR NOT NULL REFERENCES dim_account (account_code),
    cost_centre_team         VARCHAR NOT NULL REFERENCES dim_team (team_code),
    currency                 VARCHAR NOT NULL,
    amount_ccy               DOUBLE  NOT NULL,
    fx_rate                  DOUBLE  NOT NULL,
    amount_eur               DOUBLE  NOT NULL,
    vat_eur                  DOUBLE  NOT NULL,
    invoice_date             DATE    NOT NULL,
    received_date            DATE    NOT NULL,
    posted_date              DATE    NOT NULL,
    due_date                 DATE    NOT NULL,
    paid_date                DATE,
    touchless                INTEGER NOT NULL,
    po_matched               INTEGER NOT NULL,
    discount_available_eur   DOUBLE  NOT NULL,
    discount_taken_eur       DOUBLE  NOT NULL,
    paid_late                INTEGER
);

-- Services centre, logistics tariff and KPIs

CREATE TABLE fact_service_month (
    service_code     VARCHAR NOT NULL REFERENCES dim_gbs_service (service_code),
    entity_code      VARCHAR NOT NULL REFERENCES dim_entity (entity_code),
    period           VARCHAR NOT NULL,
    quantity         DOUBLE  NOT NULL,
    unit_rate_eur    DOUBLE  NOT NULL,
    markup_pct       DOUBLE  NOT NULL,
    charge_eur       DOUBLE  NOT NULL,
    internal         INTEGER NOT NULL,
    sla_metric_code  VARCHAR NOT NULL REFERENCES dim_metric (metric_code),
    sla_threshold    DOUBLE  NOT NULL,
    sla_value        DOUBLE,
    sla_met          INTEGER,
    PRIMARY KEY (service_code, entity_code, period)
);

CREATE TABLE fact_logistics_charge (
    service_code    VARCHAR NOT NULL REFERENCES dim_logistics_service (service_code),
    entity_code     VARCHAR NOT NULL REFERENCES dim_entity (entity_code),
    period          VARCHAR NOT NULL,
    quantity        DOUBLE  NOT NULL,
    unit_rate_eur   DOUBLE  NOT NULL,
    charge_eur      DOUBLE  NOT NULL,
    PRIMARY KEY (service_code, entity_code, period)
);

CREATE TABLE fact_metric_month (
    team_code      VARCHAR NOT NULL REFERENCES dim_team (team_code),
    metric_code    VARCHAR NOT NULL REFERENCES dim_metric (metric_code),
    period         VARCHAR NOT NULL,
    value          DOUBLE  NOT NULL,
    target         DOUBLE  NOT NULL,
    red_threshold  DOUBLE  NOT NULL,
    status         VARCHAR NOT NULL CHECK (status IN ('green', 'amber', 'red')),
    source         VARCHAR NOT NULL CHECK (source IN ('computed', 'storyline', 'synthetic')),
    PRIMARY KEY (team_code, metric_code, period)
);

-- ============================================================================ M3

CREATE TABLE dim_fixed_asset (
    asset_id             VARCHAR PRIMARY KEY,
    name_en              VARCHAR NOT NULL,
    name_pt              VARCHAR NOT NULL,
    account_code         VARCHAR NOT NULL REFERENCES dim_account (account_code),
    cost_centre_team     VARCHAR NOT NULL REFERENCES dim_team (team_code),
    acquisition_date     DATE    NOT NULL,
    cost_eur             DOUBLE  NOT NULL,
    useful_life_months   INTEGER NOT NULL,
    in_budget            INTEGER NOT NULL,
    story_id             VARCHAR
);

CREATE TABLE ref_budget_driver (
    fiscal_year   INTEGER NOT NULL,
    driver_code   VARCHAR NOT NULL,
    scope         VARCHAR NOT NULL,
    value         DOUBLE  NOT NULL,
    note_en       VARCHAR,
    PRIMARY KEY (fiscal_year, driver_code, scope)
);

CREATE TABLE dim_scenario (
    scenario_code   VARCHAR PRIMARY KEY,
    name_en         VARCHAR NOT NULL,
    name_pt         VARCHAR NOT NULL,
    scenario_type   VARCHAR NOT NULL CHECK (scenario_type IN ('actual', 'budget', 'forecast')),
    fiscal_year     INTEGER,
    actual_months   INTEGER,
    prepared_on     DATE
);

CREATE TABLE fact_gl_journal (
    period         VARCHAR NOT NULL,
    journal_type   VARCHAR NOT NULL,
    account_code   VARCHAR NOT NULL REFERENCES dim_account (account_code),
    cc_code        VARCHAR NOT NULL REFERENCES dim_cost_centre (cc_code),
    amount_eur     DOUBLE  NOT NULL,          -- debit positive
    PRIMARY KEY (period, journal_type, account_code, cc_code)
);

CREATE TABLE fact_plan (
    scenario_code  VARCHAR NOT NULL REFERENCES dim_scenario (scenario_code),
    period         VARCHAR NOT NULL,
    fpa_line       VARCHAR NOT NULL REFERENCES dim_fpa_line (line_code),
    cc_code        VARCHAR NOT NULL REFERENCES dim_cost_centre (cc_code),
    amount_eur     DOUBLE  NOT NULL,          -- management sign: income positive, cost negative
    PRIMARY KEY (scenario_code, period, fpa_line, cc_code)
);

CREATE TABLE fact_service_trueup (
    fiscal_year                 INTEGER NOT NULL,
    entity_code                 VARCHAR NOT NULL REFERENCES dim_entity (entity_code),
    charges_at_catalogue_eur    DOUBLE  NOT NULL,
    share_of_charges_pct        DOUBLE  NOT NULL,
    centre_cost_eur             DOUBLE  NOT NULL,
    external_share_pct          DOUBLE  NOT NULL,
    target_cost_plus_eur        DOUBLE  NOT NULL,
    correction_eur              DOUBLE  NOT NULL,
    disputed                    INTEGER NOT NULL,
    booked_eur                  DOUBLE  NOT NULL,
    status                      VARCHAR NOT NULL CHECK (status IN ('booked', 'disputed', 'settled')),
    PRIMARY KEY (fiscal_year, entity_code)
);
