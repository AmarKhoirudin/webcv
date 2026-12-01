const DATA_URL = "../cv/cv.json";

const state = {
  data: null,
  lang: "en",
  variant: "ats",
};

const els = {
  loading: document.getElementById("state-loading"),
  error: document.getElementById("state-error"),
  errorMsg: document.getElementById("error-message"),
  retryBtn: document.getElementById("retry-btn"),
  content: document.getElementById("cv-content"),
  name: document.getElementById("cv-name"),
  role: document.getElementById("cv-role"),
  contacts: document.getElementById("cv-contacts"),
  photo: document.getElementById("cv-photo"),
  profile: document.getElementById("cv-profile"),
  experience: document.getElementById("cv-experience"),
  skills: document.getElementById("cv-skills"),
  projects: document.getElementById("cv-projects"),
  education: document.getElementById("cv-education"),
  downloadPdf: document.getElementById("download-pdf"),
  printBtn: document.getElementById("print-btn"),
  modal: document.getElementById("preview-modal"),
  modalTitle: document.getElementById("modal-title"),
  modalSub: document.getElementById("modal-sub"),
  modalOpen: document.getElementById("modal-open"),
  modalClose: document.getElementById("modal-close"),
  modalBody: document.getElementById("modal-body"),
  langBtns: document.querySelectorAll("[data-lang]"),
  varBtns: document.querySelectorAll("[data-variant]"),
};

function clearNode(node) {
  while (node.firstChild) {
    node.removeChild(node.firstChild);
  }
}

function makeLink(href, text, external = true) {
  const a = document.createElement("a");
  a.href = href;
  a.textContent = text;
  if (external) {
    a.target = "_blank";
    a.rel = "noopener noreferrer";
  }
  return a;
}

function isDomainLike(text) {
  return /^[a-z0-9.-]+\.[a-z]{2,}(\/.*)?$/i.test(text.trim());
}

function renderContacts(shared) {
  clearNode(els.contacts);
  const items = [
    makeLink(`mailto:${shared.email}`, shared.email, false),
    document.createTextNode(shared.location),
    makeLink(`https://${shared.linkedin}`, shared.linkedin),
    makeLink(`https://${shared.github}`, shared.github),
  ];
  items.forEach((child) => {
    const li = document.createElement("li");
    li.appendChild(child);
    els.contacts.appendChild(li);
  });
}

function renderExperience(list) {
  clearNode(els.experience);
  if (!list.length) {
    const p = document.createElement("p");
    p.textContent = "No experience entries yet.";
    els.experience.appendChild(p);
    return;
  }

  list.forEach((exp) => {
    const row = document.createElement("article");
    row.className = "timeline-row";

    const period = document.createElement("div");
    period.className = "period";
    period.textContent = exp.period;

    const body = document.createElement("div");
    const title = document.createElement("h3");
    title.className = "entry-title";
    title.textContent = exp.role;

    const company = document.createElement("p");
    company.className = "entry-sub";
    company.textContent = exp.company;

    body.append(title, company);

    if (exp.links) {
      const linksWrap = document.createElement("p");
      linksWrap.className = "entry-links";
      exp.links.split("|").forEach((part) => {
        const domain = part.trim();
        if (domain) {
          linksWrap.appendChild(makeLink(`https://${domain}`, domain));
        }
      });
      body.appendChild(linksWrap);
    }

    const ul = document.createElement("ul");
    ul.className = "bullets";
    exp.bullets.forEach((b) => {
      const li = document.createElement("li");
      li.textContent = b;
      ul.appendChild(li);
    });
    body.appendChild(ul);

    row.append(period, body);
    els.experience.appendChild(row);
  });
}

function renderSkills(skills) {
  clearNode(els.skills);
  skills.forEach((s) => {
    const wrap = document.createElement("div");
    wrap.className = "skill-row";
    const dt = document.createElement("dt");
    dt.textContent = s.category;
    const dd = document.createElement("dd");
    dd.textContent = s.items;
    wrap.append(dt, dd);
    els.skills.appendChild(wrap);
  });
}

function renderProjects(projects) {
  clearNode(els.projects);
  projects.forEach((p) => {
    const card = document.createElement("article");
    card.className = "project-card";

    const top = document.createElement("div");
    const title = document.createElement("h3");
    title.className = "project-title";
    title.textContent = p.name;

    const tag = document.createElement("p");
    tag.className = "project-tag";
    if (isDomainLike(p.tag)) {
      tag.appendChild(makeLink(`https://${p.tag.trim()}`, p.tag));
    } else {
      tag.textContent = p.tag;
    }

    const summary = document.createElement("p");
    summary.className = "project-summary";
    summary.textContent = p.summary;

    top.append(title, tag, summary);

    const foot = document.createElement("div");
    foot.className = "project-foot";

    const stack = document.createElement("p");
    stack.className = "project-stack";
    stack.textContent = p.stack;
    foot.appendChild(stack);

    if (p.demo || (Array.isArray(p.screenshots) && p.screenshots.length)) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn-preview";
      btn.textContent = p.demo
        ? (state.lang === "id" ? "Lihat Demo" : "Interactive Demo")
        : (state.lang === "id" ? "Lihat Screenshot" : "Screenshots");
      btn.addEventListener("click", () => openPreview(p));
      foot.appendChild(btn);
    }

    card.append(top, foot);
    els.projects.appendChild(card);
  });
}

function openPreview(project) {
  clearNode(els.modalBody);
  els.modalTitle.textContent = project.name;
  els.modalSub.textContent = project.stack;

  if (project.demo) {
    els.modalOpen.hidden = false;
    els.modalOpen.href = project.demo;
    els.modalOpen.textContent = state.lang === "id" ? "Buka Tab Baru" : "Open Fullscreen";

    const frame = document.createElement("iframe");
    frame.className = "demo-frame";
    frame.src = project.demo;
    frame.title = `${project.name} interactive demo`;
    frame.loading = "lazy";
    els.modalBody.appendChild(frame);
  } else {
    els.modalOpen.hidden = true;
  }

  if (Array.isArray(project.screenshots) && project.screenshots.length) {
    const grid = document.createElement("div");
    grid.className = "shot-grid";
    project.screenshots.forEach((src, i) => {
      const img = document.createElement("img");
      img.className = "shot-img";
      img.src = src;
      img.alt = `${project.name} screenshot ${i + 1}`;
      img.loading = "lazy";
      grid.appendChild(img);
    });
    els.modalBody.appendChild(grid);
  }

  els.modal.showModal();
}

function renderEducation(list) {
  clearNode(els.education);
  list.forEach((e) => {
    const row = document.createElement("article");
    row.className = "timeline-row";

    const period = document.createElement("div");
    period.className = "period";
    period.textContent = e.period;

    const body = document.createElement("div");
    const school = document.createElement("h3");
    school.className = "entry-title";
    school.textContent = e.institution;

    const program = document.createElement("p");
    program.className = "entry-sub";
    program.textContent = e.program;

    body.append(school, program);
    row.append(period, body);
    els.education.appendChild(row);
  });
}

function render() {
  if (!state.data) return;
  const { shared, locales } = state.data;
  const loc = locales[state.lang];
  const labels = loc.labels;

  document.documentElement.lang = state.lang;
  document.title = `${shared.name} - ${loc.role}`;

  els.name.textContent = shared.name;
  els.role.textContent = loc.role;
  els.photo.src = `../cv/${shared.photo}`;
  els.photo.alt = shared.name;

  document.getElementById("heading-profile").textContent = labels.profile;
  document.getElementById("heading-experience").textContent = labels.experience;
  document.getElementById("heading-skills").textContent = labels.skills;
  document.getElementById("heading-projects").textContent = labels.projects;
  document.getElementById("heading-education").textContent = labels.education;

  document.querySelector('[data-nav="profile"]').textContent = state.lang === "id" ? "Profil" : "Profile";
  document.querySelector('[data-nav="experience"]').textContent = state.lang === "id" ? "Pengalaman" : "Experience";
  document.querySelector('[data-nav="projects"]').textContent = state.lang === "id" ? "Proyek" : "Projects";
  document.querySelector('[data-nav="skills"]').textContent = state.lang === "id" ? "Keahlian" : "Skills";
  document.querySelector('[data-nav="education"]').textContent = state.lang === "id" ? "Pendidikan" : "Education";
  els.downloadPdf.textContent = state.lang === "id" ? "Unduh PDF" : "Download PDF";
  els.downloadPdf.href = `../cv/out/CV_Amar_Khoirudin_${state.lang.toUpperCase()}_ats.pdf`;
  els.printBtn.textContent = state.lang === "id" ? "Cetak" : "Print";

  renderContacts(shared);
  els.profile.textContent = loc.profiles[state.variant];
  renderExperience(loc.experience);
  renderSkills(loc.skills);
  renderProjects(loc.projects);
  renderEducation(loc.education);

  els.langBtns.forEach((btn) => {
    const active = btn.dataset.lang === state.lang;
    btn.classList.toggle("is-active", active);
    btn.setAttribute("aria-pressed", String(active));
  });

  els.varBtns.forEach((btn) => {
    const active = btn.dataset.variant === state.variant;
    btn.classList.toggle("is-active", active);
    btn.setAttribute("aria-pressed", String(active));
  });
}

async function loadCV() {
  els.loading.hidden = false;
  els.error.hidden = true;
  els.content.hidden = true;

  try {
    const res = await fetch(DATA_URL, { cache: "no-store" });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    state.data = await res.json();
    els.loading.hidden = true;
    els.content.hidden = false;
    render();
  } catch (err) {
    els.loading.hidden = true;
    els.error.hidden = false;
    els.errorMsg.textContent = `Could not load ${DATA_URL} (${err.message}). Run a local HTTP server from the desain/ folder.`;
  }
}

els.langBtns.forEach((btn) => {
  btn.addEventListener("click", () => {
    state.lang = btn.dataset.lang;
    render();
  });
});

els.varBtns.forEach((btn) => {
  btn.addEventListener("click", () => {
    state.variant = btn.dataset.variant;
    render();
  });
});

els.retryBtn.addEventListener("click", loadCV);
els.printBtn.addEventListener("click", () => window.print());
els.modalClose.addEventListener("click", () => els.modal.close());
els.modal.addEventListener("click", (e) => {
  if (e.target === els.modal) els.modal.close();
});
els.modal.addEventListener("close", () => clearNode(els.modalBody));

loadCV();

