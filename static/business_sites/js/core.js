/* Umumiy interaktivlik: mobil menyu, katalog qidiruvi, tanlovlar va to‘lov maydoni. */
(() => {
  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

  const menuButton = $(".menu-btn");
  const nav = $("#nav");
  if (menuButton && nav) {
    const setMenu = (open) => {
      nav.classList.toggle("is-open", open);
      menuButton.setAttribute("aria-expanded", String(open));
      menuButton.textContent = open ? "Yopish" : "Menyu";
    };
    menuButton.addEventListener("click", () => setMenu(!nav.classList.contains("is-open")));
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && nav.classList.contains("is-open")) { setMenu(false); menuButton.focus(); }
    });
  }

  /* o‘ / o' / o` kabi turli yozuvlar bir xil qidirilsin. */
  const normalize = (text) => text.toLowerCase().replace(/[‘’'`ʻʼ]/g, "");
  const tools = $("[data-tools]");
  if (tools) {
    tools.hidden = false;
    const search = $("#catalog-search");
    const filters = $$("[data-filter]", tools);
    let section = "";
    const apply = () => {
      const query = normalize(search.value.trim());
      let total = 0;
      $$(".group").forEach((group) => {
        let visible = 0;
        $$(".item", group).forEach((item) => {
          const match = normalize(item.dataset.search).includes(query) && (!section || group.dataset.group === section);
          item.hidden = !match;
          visible += match ? 1 : 0;
        });
        group.hidden = visible === 0;
        total += visible;
      });
      $("#catalog-count").textContent = `${total} ta natija`;
      $("#empty-catalog").hidden = total !== 0;
    };
    search.addEventListener("input", apply);
    filters.forEach((button) => button.addEventListener("click", () => {
      section = button.dataset.filter;
      filters.forEach((other) => other.setAttribute("aria-pressed", String(other === button)));
      apply();
    }));
    const wanted = new URLSearchParams(location.search).get("q");
    if (wanted) search.value = wanted;
    apply();
  }

  /* Tanlov bloki: [data-picker] ichidagi [data-pick] tugmasi mos [data-panel] ni ochadi. */
  $$("[data-picker]").forEach((picker) => {
    const buttons = $$("[data-pick]", picker);
    const select = (id) => {
      picker.dataset.active = id;
      buttons.forEach((button) => button.setAttribute("aria-pressed", String(button.dataset.pick === id)));
      $$("[data-panel]", picker).forEach((panel) => { panel.hidden = panel.dataset.panel !== id; });
      picker.dispatchEvent(new CustomEvent("pick", { detail: id }));
    };
    buttons.forEach((button) => {
      button.addEventListener("click", () => select(button.dataset.pick));
      if (button.tagName.toLowerCase() !== "button") {
        button.addEventListener("keydown", (event) => {
          if (event.key === "Enter" || event.key === " ") { event.preventDefault(); select(button.dataset.pick); }
        });
      }
    });
    if (buttons.length) select(picker.dataset.picker || buttons[0].dataset.pick);
  });

  /* Sana maydonlari: o‘tgan kun tanlanmaydi, tugash sanasi boshlanishdan keyin. */
  const iso = (date) => `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
  $$('input[type="date"]').forEach((input) => { if (!input.min) input.min = iso(new Date()); });
  $$("[data-after]").forEach((end) => {
    const start = $(`[name="${end.dataset.after}"]`, end.form);
    start?.addEventListener("change", () => {
      if (!start.value) return;
      const next = new Date(`${start.value}T00:00`);
      next.setDate(next.getDate() + 1);
      end.min = iso(next);
      if (end.value && end.value < end.min) end.value = end.min;
      end.dispatchEvent(new Event("change"));
    });
  });

  const cardBlock = $("[data-card-pay]");
  if (cardBlock) {
    const methods = $$('input[name="payment_method"]');
    const update = () => { cardBlock.hidden = !methods.some((method) => method.checked && method.value === "card"); };
    methods.forEach((method) => method.addEventListener("change", update));
    update();
  }

  $(".has-error input, .has-error select, .has-error textarea")?.focus();
})();
