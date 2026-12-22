import { createApp } from "./src/app.js";
import { config } from "./src/config.js";
import { createDb, createUser } from "./src/db.js";

const db = await createDb();
const demo = await createUser(db, "Demo Customer");
createApp(db).listen(config.port, "127.0.0.1", () => {
  console.log(`QuickCart is running on http://localhost:${config.port}`);
  console.log(`Demo login for this run: Authorization: Bearer ${demo.token}`);
});
