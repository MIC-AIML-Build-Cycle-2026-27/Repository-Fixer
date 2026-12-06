const express = require("express");
const db = require("./db");
const app = express();

app.get("/users/:id", (req, res) => {
  db.query("SELECT * FROM users WHERE id = " + req.params.id, (err, rows) => {
    res.json(rows);
  });
});
