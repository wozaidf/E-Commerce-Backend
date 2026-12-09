CREATE TABLE IF NOT EXISTS inventory_logs (
    id BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    product_id BIGINT UNSIGNED NOT NULL,
    delta INT NOT NULL,
    before_stock INT NOT NULL,
    after_stock INT NOT NULL,
    reason VARCHAR(255) NOT NULL,
    operator_id BIGINT UNSIGNED NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_inventory_logs_before_stock CHECK (before_stock >= 0),
    CONSTRAINT chk_inventory_logs_after_stock CHECK (after_stock >= 0),
    CONSTRAINT chk_inventory_logs_delta CHECK (delta <> 0),
    CONSTRAINT chk_inventory_logs_stock_balance CHECK (after_stock = before_stock + delta),
    CONSTRAINT fk_inventory_logs_product FOREIGN KEY (product_id)
        REFERENCES products(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT fk_inventory_logs_operator FOREIGN KEY (operator_id)
        REFERENCES users(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    INDEX idx_inventory_logs_product_created_at (product_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
