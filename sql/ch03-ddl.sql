-- ch03 建表脚本（权威定义）
-- ORM 只做映射，不用 metadata.create_all
-- 注意：faq 表由 ch02-ddl.sql 创建，ch03 起 query_faq 改走向量检索，不再查 faq

CREATE TABLE IF NOT EXISTS knowledge_chunks (
    id                BIGINT       NOT NULL AUTO_INCREMENT,
    category          VARCHAR(255) NOT NULL,
    questions         TEXT         NOT NULL,
    answer            TEXT         NOT NULL,
    section_path      VARCHAR(512) NULL,
    content_type      VARCHAR(32)  NULL,
    is_key_clause     INT          NOT NULL DEFAULT 0,
    prev_chunk_id     BIGINT       NULL,
    next_chunk_id     BIGINT       NULL,
    vector_id         VARCHAR(64)  NULL,
    vectorize_status  ENUM('pending','done') NOT NULL DEFAULT 'pending',
    created_at        DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at        DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_vectorize_status (vectorize_status),
    KEY idx_content_type (content_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS qa_extraction_staging (
    id          BIGINT       NOT NULL AUTO_INCREMENT,
    batch_no    VARCHAR(64)  NOT NULL,
    source_ref  VARCHAR(255) NULL,
    question    TEXT         NOT NULL,
    answer      TEXT         NOT NULL,
    status      ENUM('extracted','kept','discarded') NOT NULL DEFAULT 'extracted',
    created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_status (status),
    KEY idx_batch_no (batch_no)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;