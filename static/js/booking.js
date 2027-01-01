const form = document.getElementById("booking");
const slot = document.getElementById("slot");
const note = document.getElementById("slot-status");
let latest = 0;

async function loadSlots() {
  const request = ++latest;
  slot.replaceChildren(new Option("Choose a time", ""));
  note.textContent = "";
  if (!form.date.value) return;
  const query = new URLSearchParams({ center: form.center.value, date: form.date.value, package: form.package.value });
  try {
    const response = await fetch(`${form.dataset.slots}?${query}`);
    const data = await response.json();
    if (request !== latest) return;
    if (!response.ok) throw new Error(data.error);
    data.slots.forEach(s => slot.add(new Option(s.label, s.id)));
    if (!data.slots.length) note.textContent = "No free times on this date. Try another.";
  } catch (error) {
    if (request === latest) note.textContent = "Could not load times. Refresh the page and try again.";
  }
}
["center", "date", "package"].forEach(id => document.getElementById(id).addEventListener("change", loadSlots));
loadSlots();
