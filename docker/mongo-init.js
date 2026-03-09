// Runs once on first container startup.
// Creates the app user with readWrite access and initialises collections.
db = db.getSiblingDB("mongo_crud");

db.createUser({
  user: "app_user",
  pwd: "app_password",
  roles: [{ role: "readWrite", db: "mongo_crud" }],
});

db.createCollection("items");
db.createCollection("file_metadata");
