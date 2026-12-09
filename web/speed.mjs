const $ = (id) => document.getElementById(id);
async function show() {
  const r = await fetch("./pagespeed.json");
  if (!r.ok) return;
  const rows = await r.json();
  if (!rows.length) return;
  const pages = [...new Set(rows.map((x) => x.url))].reverse();
  for (const url of pages) $("speed-page").add(new Option(url, url));
  const metrics = {
    score: ["Performance score", 100, " / 100", 1],
    lcp: ["Largest content appears", 0, " s", 1000],
    cls: ["Layout shift", 0, "", 1],
  };
  function render() {
    const data = rows
        .filter((x) => x.url === $("speed-page").value)
        .slice(-30)
        .reverse(),
      key = $("speed-metric").value;
    const [title, max, unit, scale] = metrics[key],
      top = max || Math.max(0.001, ...data.map((x) => x[key] / scale));
    $("speed-list").replaceChildren();
    $("speed-label").textContent =
      title +
      " · " +
      (key === "score" ? "higher is better" : "lower is better") +
      " · " +
      data.length +
      " saved runs shown";
    for (const row of data) {
      const line = document.createElement("li"),
        bar = document.createElement("meter");
      bar.min = 0;
      bar.max = top;
      bar.value = row[key] / scale;
      bar.setAttribute("aria-hidden", "true");
      line.append(
        row.at.slice(0, 10) +
          " · " +
          row.at.slice(11, 16) +
          " UTC · Lighthouse " +
          row.version,
        bar,
        String(row[key] / scale) + unit,
      );
      $("speed-list").append(line);
    }
  }
  $("speed-page").onchange = $("speed-metric").onchange = render;
  render();
  $("speed-history").hidden = false;
}
show().catch(() => {});
