function showGreeting() {
  const name = new URLSearchParams(window.location.search).get("name");
  document.getElementById("greeting").textContent = "Hello, " + name;
}
