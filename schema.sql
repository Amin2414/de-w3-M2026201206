-- ============================================================================
--  Həftə 3 — Ulduz sxemi (star schema) DDL
--  Domen: fitnes klubu — üzv (person) / məşq (item) / ziyarət (event)
--  Tələbə ID: M2026201206 · Qrup: M656a2 · DB: DuckDB 2.0
--
--  Dənəvərlik (grain): fact_events-də BİR SƏTİR = BİR ziyarət qeydi
--  (bir üzvün bir məşqə bir gündə bir filialda gəlişi;
--   quantity = həmin qeyddəki giriş sayı, amount = quantity × unit_price).
--
--  Sxem ulduzdur: fakt mərkəzdə, 4 ölçü (dim_date, dim_person, dim_item,
--  dim_branch) birbaşa ona bağlıdır. dim_person SCD tip 2-dir.
-- ============================================================================

DROP TABLE IF EXISTS fact_events;
DROP TABLE IF EXISTS dim_person;
DROP TABLE IF EXISTS dim_item;
DROP TABLE IF EXISTS dim_branch;
DROP TABLE IF EXISTS dim_date;
DROP SEQUENCE IF EXISTS seq_person_key;
DROP SEQUENCE IF EXISTS seq_item_key;

-- Surroqat açarlar (DuckDB-də IDENTITY yoxdur, ardıcıllıq istifadə olunur).
CREATE SEQUENCE seq_person_key START 1;
CREATE SEQUENCE seq_item_key   START 1;


-- ----------------------------------------------------------------------------
-- 1. dim_date — təqvim ölçüsü (date_key = YYYYMMDD, mənasız surroqat açar)
-- ----------------------------------------------------------------------------
CREATE TABLE dim_date (
    date_key     INTEGER      PRIMARY KEY,
    full_date    DATE         NOT NULL UNIQUE,
    year         SMALLINT     NOT NULL,
    quarter      SMALLINT     NOT NULL,
    month        SMALLINT     NOT NULL,
    month_name   VARCHAR(20)  NOT NULL,
    month_short  VARCHAR(3)   NOT NULL,
    day_of_week  SMALLINT     NOT NULL,          -- 1 = bazar ertəsi (ISO)
    day_name     VARCHAR(20)  NOT NULL,
    is_weekend   BOOLEAN      NOT NULL,
    -- SMALLINT * 10000 INT16-da daşır (2026 * 10000), ona görə əvvəlcə INTEGER-ə çevrilir
    CONSTRAINT chk_date_key CHECK (date_key = CAST(year AS INTEGER) * 10000
                                              + CAST(month AS INTEGER) * 100
                                              + CAST(day(full_date) AS INTEGER)),
    CONSTRAINT chk_quarter  CHECK (quarter BETWEEN 1 AND 4),
    CONSTRAINT chk_month    CHECK (month BETWEEN 1 AND 12),
    CONSTRAINT chk_dow      CHECK (day_of_week BETWEEN 1 AND 7),
    CONSTRAINT chk_weekend  CHECK (is_weekend = (day_of_week IN (6, 7)))
);


-- ----------------------------------------------------------------------------
-- 2. dim_branch — filial ölçüsü (kiçik, denormallaşdırılmış)
-- ----------------------------------------------------------------------------
CREATE TABLE dim_branch (
    branch_key   INTEGER     PRIMARY KEY,
    branch_name  VARCHAR(30) NOT NULL UNIQUE,
    district     VARCHAR(30) NOT NULL,
    CONSTRAINT chk_branch_name CHECK (length(trim(branch_name)) >= 3)
);


-- ----------------------------------------------------------------------------
-- 3. dim_item — məşq ölçüsü
--    item_key  : surroqat açar (sistemin verdiyi ardıcıl ədəd)
--    item_id   : mənbənin təbii açarı (generatorun verdiyi ID)
-- ----------------------------------------------------------------------------
CREATE TABLE dim_item (
    item_key    INTEGER       PRIMARY KEY DEFAULT nextval('seq_item_key'),
    item_id     INTEGER       NOT NULL UNIQUE,
    title       VARCHAR(60)   NOT NULL,
    category    CHAR(1)       NOT NULL,
    list_price  DECIMAL(10,2) NOT NULL,
    CONSTRAINT chk_category   CHECK (category IN ('A','B','C','D')),
    CONSTRAINT chk_list_price CHECK (list_price > 0)
);


-- ----------------------------------------------------------------------------
-- 4. dim_person — üzv ölçüsü, SCD tip 2
--    Hər filial/plan dəyişikliyi yeni sətir yaradır; köhnə sətir bağlanır.
--    Cari versiya: is_current = TRUE, valid_to = '9999-12-31'.
-- ----------------------------------------------------------------------------
CREATE TABLE dim_person (
    person_key  INTEGER      PRIMARY KEY DEFAULT nextval('seq_person_key'),
    person_id   INTEGER      NOT NULL,            -- mənbənin təbii açarı
    name        VARCHAR(40)  NOT NULL,
    branch_key  INTEGER      NOT NULL,
    plan        VARCHAR(10)  NOT NULL,
    valid_from  DATE         NOT NULL,
    valid_to    DATE         NOT NULL,
    is_current  BOOLEAN      NOT NULL,
    CONSTRAINT fk_person_branch  FOREIGN KEY (branch_key) REFERENCES dim_branch(branch_key),
    CONSTRAINT chk_plan          CHECK (plan IN ('standart','premium')),
    CONSTRAINT chk_valid_period  CHECK (valid_from <= valid_to),
    CONSTRAINT chk_current_open  CHECK (is_current = FALSE OR valid_to = DATE '9999-12-31'),
    CONSTRAINT uq_person_version UNIQUE (person_id, valid_from)
);


-- ----------------------------------------------------------------------------
-- 5. fact_events — ziyarət faktı
--    Bütün xarici açarlar NOT NULL: ölçüsü olmayan fakt yaramır.
--    amount = quantity × unit_price — CHECK bunu bazada qoruyur.
-- ----------------------------------------------------------------------------
CREATE TABLE fact_events (
    event_id    INTEGER       PRIMARY KEY,        -- mənbənin hadisə açarı
    date_key    INTEGER       NOT NULL,
    person_key  INTEGER       NOT NULL,
    item_key    INTEGER       NOT NULL,
    branch_key  INTEGER       NOT NULL,
    quantity    SMALLINT      NOT NULL,
    unit_price  DECIMAL(10,2) NOT NULL,           -- ziyarət anındaki qiymət (snapshot)
    amount      DECIMAL(12,2) NOT NULL,
    CONSTRAINT fk_fact_date   FOREIGN KEY (date_key)   REFERENCES dim_date(date_key),
    CONSTRAINT fk_fact_person FOREIGN KEY (person_key) REFERENCES dim_person(person_key),
    CONSTRAINT fk_fact_item   FOREIGN KEY (item_key)   REFERENCES dim_item(item_key),
    CONSTRAINT fk_fact_branch FOREIGN KEY (branch_key) REFERENCES dim_branch(branch_key),
    CONSTRAINT chk_quantity   CHECK (quantity BETWEEN 1 AND 4),
    CONSTRAINT chk_unit_price CHECK (unit_price > 0),
    CONSTRAINT chk_amount     CHECK (amount = quantity * unit_price)
);

-- Analitik sorğular üçün indekslər.
-- Qeyd: idx_fact_person BİLƏRƏKDƏN burada yaradılmır — 6(f) tapşırığında
-- indeksin təsirini EXPLAIN ANALYZE ilə ölçmək üçün scripts/04_explain.py
-- onu sorğudan əvvəl/sonra yaradır.
CREATE INDEX idx_fact_date         ON fact_events(date_key);
CREATE INDEX idx_fact_item         ON fact_events(item_key);
CREATE INDEX idx_fact_branch       ON fact_events(branch_key);
CREATE INDEX idx_person_natural    ON dim_person(person_id);
