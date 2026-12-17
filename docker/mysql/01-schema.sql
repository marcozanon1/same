CREATE TABLE extracoes_prontuario (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    documento_sha256 CHAR(64) CHARACTER SET ascii NOT NULL,
    pagina INT UNSIGNED NOT NULL CHECK (pagina > 0),
    texto LONGTEXT,
    dados JSON,
    criado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (texto IS NOT NULL OR dados IS NOT NULL),
    INDEX idx_documento_pagina (documento_sha256, pagina)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
