// 1. tooltip for the charts, 2. active chapter in the top menu, 3. salary guide
const faNum = v => v.toLocaleString("fa-IR", {maximumFractionDigits: 1});

const tip = document.getElementById("tip");
document.addEventListener("pointerover", e => {
  const mark = e.target.closest("[data-tip]");
  tip.hidden = !mark;
  if (!mark) return;
  tip.textContent = mark.dataset.tip;
  const box = mark.getBoundingClientRect();
  const left = box.width > 200 ? e.clientX : box.left + box.width / 2;
  tip.style.left = Math.min(Math.max(left - tip.offsetWidth / 2, 8), innerWidth - tip.offsetWidth - 8) + "px";
  const above = Math.max(box.top, 60) - tip.offsetHeight - 6;
  tip.style.top = (above > 56 ? above : box.bottom + 6) + "px";
});
addEventListener("scroll", () => { tip.hidden = true; }, {passive: true});

const tabs = [...document.querySelectorAll(".tabs a")];
const parts = tabs.map(a => document.querySelector(a.hash));
function markTab() {
  let now = 0;
  parts.forEach((p, i) => { if (p.getBoundingClientRect().top < innerHeight * 0.35) now = i; });
  tabs.forEach((a, i) => {
    if (i === now && a.getAttribute("aria-current") !== "true") {
      a.setAttribute("aria-current", "true");
      const bar = a.parentElement;
      bar.scrollLeft += a.getBoundingClientRect().left - bar.getBoundingClientRect().left - bar.clientWidth / 2 + a.offsetWidth / 2;
    } else if (i !== now) a.removeAttribute("aria-current");
  });
}
addEventListener("scroll", markTab, {passive: true});
markTab();

const guide = JSON.parse(document.getElementById("guide-data").textContent);
const select = document.getElementById("job");
const out = document.getElementById("guide-out");
const top_ = Math.max(...Object.values(guide).flat().map(r => r[4]));
function showGuide() {
  out.innerHTML = guide[select.value].map(([exp, ads, low, mid, high]) => `
    <div class="g-row"><span class="lab">${exp}<small>${faNum(ads)} آگهی</small></span>
    <span class="track"><b style="inset-inline-start:${low / top_ * 100}%;inline-size:${Math.max(high - low, 0.4) / top_ * 100}%"></b>
    <i style="inset-inline-start:${mid / top_ * 100}%"></i></span>
    <span class="val"><strong>${faNum(mid)}</strong><small>${faNum(low)} تا ${faNum(high)}</small></span></div>`).join("");
}
select.addEventListener("change", showGuide);
showGuide();
