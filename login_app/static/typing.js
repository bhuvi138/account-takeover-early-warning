(function () {
  var pw = document.getElementById("password"), out = document.getElementById("typing_speed");
  var last = null, total = 0, count = 0;
  pw.addEventListener("keydown", function () {
    var now = performance.now();
    if (last !== null) { total += now - last; count++; out.value = (total / count).toFixed(2); }
    last = now;
  });
})();
