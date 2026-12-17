CREATE TABLE IF NOT EXISTS prontuarios (
    id_processamento CHAR(32) CHARACTER SET ascii COLLATE ascii_bin PRIMARY KEY,
    nome_paciente VARCHAR(255) NOT NULL,
    cpf CHAR(11) CHARACTER SET ascii NOT NULL,
    data_internacao DATE NOT NULL,
    registro VARCHAR(50) CHARACTER SET ascii NOT NULL,
    prontuario VARCHAR(50) CHARACTER SET ascii NOT NULL,
    convenio VARCHAR(150) NOT NULL,
    digitalizador VARCHAR(255) NOT NULL,
    quantidade_paginas INT UNSIGNED NOT NULL CHECK (quantidade_paginas > 0),
    criado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_internacao (prontuario, registro)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
