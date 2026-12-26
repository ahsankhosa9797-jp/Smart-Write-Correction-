const $ = (id) => document.getElementById(id);
let paragraphs = [],
  errors = [],
  corrected = [];

function el(tag, text, className) {
  const node = document.createElement(tag);
  node.textContent = text;
  if (className) node.className = className;
  return node;
}

async function request(url, options) {
  const response = await fetch(url, options);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || "Request failed.");
  return data;
}

const asJson = (body) => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

function reset() {
  errors = [];
  $("errors").textContent = "Check your text to see errors here.";
  $("count").textContent = "";
  $("result").hidden = true;
  $("acceptAll").disabled = $("apply").disabled = true;
}

async function check() {
  reset();
  const text = $("text").value;
  $("check").disabled = true;
  $("status").textContent = "Checking. The first check can take a few minutes.";
  try {
    const data = await request("/api/analyze", asJson({ text }));
    if ($("text").value !== text) return;
    paragraphs = data.paragraphs;
    errors = data.errors;
    render();
    $("status").textContent = "Check complete.";
  } catch (error) {
    $("status").textContent = error.message;
  } finally {
    $("check").disabled = false;
  }
}

function decide(error, state) {
  error.state = state;
  $("result").hidden = true;
  render();
}

function render() {
  const list = $("errors");
  const scroll = list.scrollTop;
  list.textContent = errors.length ? "" : "No errors found.";
  $("count").textContent = `(${errors.length})`;
  for (const error of errors) {
    const card = el("div", "", `card ${error.state || ""}`);
    const wrong = el("p", "");
    wrong.append(el("del", error.original));
    card.append(
      el("strong", `${error.type} error, paragraph ${error.paragraph + 1}`),
      wrong,
      el("p", error.message),
    );
    const row = el("div", "", "row");
    if (error.suggestions.length) {
      const select = el("select", "");
      select.setAttribute("aria-label", "Suggestion");
      error.suggestions.forEach((s) =>
        select.add(new Option(s.trim() ? s : "(fix spacing)", s)),
      );
      select.value = error.choice ?? error.suggestions[0];
      select.onchange = () => {
        error.choice = select.value;
        $("result").hidden = true;
      };
      const accept = el(
        "button",
        "Accept",
        error.state === "accepted" ? "active" : "",
      );
      accept.onclick = () => decide(error, "accepted");
      row.append(select, accept);
    } else {
      row.append(
        el("em", "No automatic fix. Please edit the sentence yourself."),
      );
    }
    const reject = el(
      "button",
      "Reject",
      error.state === "rejected" ? "active" : "",
    );
    reject.onclick = () => decide(error, "rejected");
    row.append(reject);
    card.append(row);
    list.append(card);
  }
  list.scrollTop = scroll;
  $("acceptAll").disabled = !errors.some((e) => e.suggestions.length);
  $("apply").disabled = !errors.some((e) => e.state === "accepted");
}

function applyAccepted() {
  corrected = paragraphs.map((paragraph, number) => {
    // Array.from keeps positions equal to Python's (emoji safe).
    const chars = Array.from(paragraph);
    errors
      .filter((e) => e.paragraph === number && e.state === "accepted")
      .sort((a, b) => b.start - a.start) // right to left keeps positions valid
      .forEach((e) =>
        chars.splice(e.start, e.end - e.start, e.choice ?? e.suggestions[0]),
      );
    return chars.join("");
  });
  $("corrected").textContent = corrected.join("\n");
  $("result").hidden = false;
  $("result").scrollIntoView();
}

$("check").onclick = check;
$("apply").onclick = applyAccepted;
$("text").oninput = reset;
$("acceptAll").onclick = () => {
  errors
    .filter((e) => e.suggestions.length)
    .forEach((e) => (e.state = "accepted"));
  $("result").hidden = true;
  render();
};

$("file").onchange = async () => {
  const file = $("file").files[0];
  if (!file) return;
  const form = new FormData();
  form.append("file", file);
  try {
    const data = await request("/api/upload", { method: "POST", body: form });
    $("text").value = data.text;
    await check();
  } catch (error) {
    $("status").textContent = error.message;
  }
  $("file").value = "";
};

$("download").onclick = async () => {
  const response = await fetch(
    "/api/download",
    asJson({ paragraphs: corrected }),
  );
  if (!response.ok) {
    $("status").textContent = "Download failed.";
    return;
  }
  const link = document.createElement("a");
  link.href = URL.createObjectURL(await response.blob());
  link.download = "corrected.docx";
  link.click();
  URL.revokeObjectURL(link.href);
};

// Auto correct: accept every suggestion (except rejected ones) and apply it
$("auto").onclick = () => {
  const fixable = errors.filter(
    (e) => e.suggestions.length && e.state !== "rejected",
  );
  if (!fixable.length) {
    $("status").textContent = "Nothing to correct. Check your text first.";
    return;
  }
  fixable.forEach((e) => (e.state = "accepted"));
  render();
  applyAccepted();
};
