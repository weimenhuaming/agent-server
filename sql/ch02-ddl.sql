-- ch02 建表脚本（权威定义）
-- ORM 只做映射，不用 metadata.create_all

CREATE TABLE IF NOT EXISTS conversations (
    id          BIGINT       NOT NULL AUTO_INCREMENT,
    user_id     VARCHAR(64)  NOT NULL,
    status      ENUM('进行中','已转人工','已结束') NOT NULL DEFAULT '进行中',
    created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_user_id (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS messages (
    id               BIGINT   NOT NULL AUTO_INCREMENT,
    conversation_id  BIGINT   NOT NULL,
    role             ENUM('user','assistant','tool') NOT NULL,
    content          TEXT     NULL,
    tool_calls       JSON     NULL,
    tool_call_id     VARCHAR(64) NULL,
    created_at       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_conversation (conversation_id),
    CONSTRAINT fk_messages_conversation FOREIGN KEY (conversation_id) REFERENCES conversations (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS faq (
    id          BIGINT       NOT NULL AUTO_INCREMENT,
    question    VARCHAR(512) NOT NULL,
    answer      TEXT         NOT NULL,
    category    VARCHAR(64)  NOT NULL,
    created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS tickets (
    ticket_no        VARCHAR(32)  NOT NULL,
    conversation_id  BIGINT       NOT NULL,
    description      TEXT         NOT NULL,
    ticket_type      ENUM('售后','投诉','咨询') NOT NULL,
    status           ENUM('待处理','已处理') NOT NULL DEFAULT '待处理',
    created_at       DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (ticket_no),
    KEY idx_ticket_conversation (conversation_id),
    CONSTRAINT fk_tickets_conversation FOREIGN KEY (conversation_id) REFERENCES conversations (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;