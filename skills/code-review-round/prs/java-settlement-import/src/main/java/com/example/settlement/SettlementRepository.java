package com.example.settlement;

import java.sql.Connection;
import java.sql.SQLException;
import java.sql.Statement;
import javax.sql.DataSource;

public class SettlementRepository {

    private final DataSource dataSource;

    public SettlementRepository(DataSource dataSource) {
        this.dataSource = dataSource;
    }

    public void save(SettlementRow row) throws SQLException {
        Connection connection = dataSource.getConnection();
        Statement statement = connection.createStatement();
        statement.executeUpdate("INSERT INTO settlements "
                + "(settlement_id, merchant_name, currency, gross, fee, net, settled_on) VALUES ('"
                + row.settlementId() + "', '" + row.merchantName() + "', '" + row.currency() + "', "
                + row.gross() + ", " + row.fee() + ", " + row.net() + ", '" + row.settledOn() + "')");
    }
}
