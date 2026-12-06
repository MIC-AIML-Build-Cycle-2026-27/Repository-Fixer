const { exec } = require("child_process");

function listDir(req, res) {
  exec("ls -la " + req.query.dir, (err, stdout) => {
    res.send(stdout);
  });
}

module.exports = { listDir };
