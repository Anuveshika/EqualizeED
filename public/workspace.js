const STORAGE_KEY = "equalizeed.local-workspace.v1";
const RULE_VERSION = "allocation-v1.0";

const today = () => new Date().toISOString().slice(0, 10);
const makeId = (prefix) => `${prefix}-${globalThis.crypto?.randomUUID?.() ?? `${Date.now()}-${Math.random().toString(16).slice(2)}`}`;

const SAMPLE_STATE = {
  schemaVersion: 1,
  resources: [
    {id:"res-laptop-001",institution:"Northview College",type:"laptop",name:"Lenovo 100e laptops",quantity:25,tags:["wifi","usb-c"],condition:"good",replacementValue:32000,repairCost:1200,distanceKm:4.8,availableDate:"2026-08-24"},
    {id:"res-book-001",institution:"Central City School",type:"book",name:"Secondary science textbooks",quantity:80,tags:["science","grades-9-10"],condition:"excellent",replacementValue:650,repairCost:0,distanceKm:8.4,availableDate:"2026-08-25"},
    {id:"res-kit-001",institution:"Metro Polytechnic",type:"lab-kit",name:"Arduino classroom kits",quantity:14,tags:["arduino","electronics"],condition:"repairable",replacementValue:4800,repairCost:650,distanceKm:12.2,availableDate:"2026-08-26"}
  ],
  needs: [
    {id:"need-laptop-001",institution:"Riverside Library",type:"laptop",quantity:18,tags:["wifi"],urgency:4,verifiedLearners:18,requestedAt:"2026-08-24"},
    {id:"need-book-001",institution:"Horizon Training Centre",type:"book",quantity:64,tags:["science"],urgency:3,verifiedLearners:64,requestedAt:"2026-08-25"},
    {id:"need-kit-001",institution:"Greenfield Academy",type:"lab-kit",quantity:12,tags:["arduino"],urgency:3,verifiedLearners:12,requestedAt:"2026-08-26"}
  ],
  proposals: []
};

const clone = (value) => JSON.parse(JSON.stringify(value));
const validArray = (value) => Array.isArray(value) ? value : [];

function loadState() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY));
    if (saved?.schemaVersion === 1 && Array.isArray(saved.resources) && Array.isArray(saved.needs)) {
      return {schemaVersion:1, resources:saved.resources, needs:saved.needs, proposals:validArray(saved.proposals)};
    }
  } catch (error) {
    console.warn("EqualizeED could not read saved workspace state", error);
  }
  return clone(SAMPLE_STATE);
}

let state = loadState();
let toastTimer;

const el = (id) => document.getElementById(id);
const formatNumber = (number) => new Intl.NumberFormat("en-IN").format(Number(number) || 0);
const formatMoney = (number) => new Intl.NumberFormat("en-IN", {style:"currency",currency:"INR",maximumFractionDigits:0}).format(Number(number) || 0);
const labelType = (type) => ({laptop:"Laptop",book:"Book","lab-kit":"Laboratory kit",calculator:"Calculator",projector:"Projector","assistive-device":"Assistive device",other:"Other"}[type] || type);
const iconType = (type) => ({laptop:"▣",book:"▤","lab-kit":"⚗",calculator:"⌗",projector:"◫","assistive-device":"◎",other:"◇"}[type] || "◇");
const escapeHtml = (value) => String(value ?? "").replace(/[&<>'"]/g, (character) => ({"&":"&amp;","<":"&lt;",">":"&gt;","'":"&#39;",'"':"&quot;"}[character]));
const normalizeTags = (value) => String(value || "").split(",").map((tag) => tag.trim().toLowerCase()).filter(Boolean).filter((tag,index,list) => list.indexOf(tag) === index);

function persist() {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  render();
}

function notify(message) {
  const toast = el("toast");
  toast.textContent = message;
  toast.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove("show"), 2600);
}

function invalidateProposals() {
  if (state.proposals.length) state.proposals = [];
}

function emptyState(title, description) {
  return `<div class="empty-state"><strong>${escapeHtml(title)}</strong><p>${escapeHtml(description)}</p></div>`;
}

function tagMarkup(tags) {
  return validArray(tags).length ? `<div class="tag-row">${tags.map((tag) => `<span class="tag">${escapeHtml(tag)}</span>`).join("")}</div>` : `<div class="tag-row"><span class="tag">no compatibility tags</span></div>`;
}

function renderResources() {
  el("resourceList").innerHTML = state.resources.length ? state.resources.map((resource) => `
    <article class="record-card">
      <div class="record-title"><span class="type-icon" aria-hidden="true">${iconType(resource.type)}</span><div><strong>${escapeHtml(resource.name)}</strong><small>${escapeHtml(resource.institution)} · ${escapeHtml(labelType(resource.type))}</small></div></div>
      <div class="record-stat"><span>Available</span><strong>${formatNumber(resource.quantity)}</strong></div>
      <div class="record-meta"><span>${escapeHtml(resource.condition)} · ${formatNumber(resource.distanceKm)} km</span><strong>${formatMoney(resource.replacementValue)} / unit</strong>${tagMarkup(resource.tags)}</div>
      <div class="record-actions"><button class="icon-button" type="button" data-action="edit-resource" data-id="${escapeHtml(resource.id)}" aria-label="Edit ${escapeHtml(resource.name)}">✎</button><button class="icon-button delete" type="button" data-action="delete-resource" data-id="${escapeHtml(resource.id)}" aria-label="Delete ${escapeHtml(resource.name)}">×</button></div>
    </article>`).join("") : emptyState("No inventory records yet", "Add a resource to make it available for matching.");
}

function renderNeeds() {
  el("needList").innerHTML = state.needs.length ? state.needs.map((need) => `
    <article class="record-card need-card">
      <div class="record-title"><span class="type-icon" aria-hidden="true">${iconType(need.type)}</span><div><strong>${escapeHtml(labelType(need.type))} request</strong><small>${escapeHtml(need.institution)} · requested ${escapeHtml(need.requestedAt)}</small></div></div>
      <div class="record-stat"><span>Requested</span><strong>${formatNumber(need.quantity)}</strong></div>
      <div class="record-meta"><span>Urgency ${formatNumber(need.urgency)} / 5</span><strong>${formatNumber(need.verifiedLearners)} verified learners</strong>${tagMarkup(need.tags)}</div>
      <div class="record-actions"><button class="icon-button" type="button" data-action="edit-need" data-id="${escapeHtml(need.id)}" aria-label="Edit ${escapeHtml(need.institution)} request">✎</button><button class="icon-button delete" type="button" data-action="delete-need" data-id="${escapeHtml(need.id)}" aria-label="Delete ${escapeHtml(need.institution)} request">×</button></div>
    </article>`).join("") : emptyState("No need records yet", "Add a verified institutional request to test allocation.");
}

function renderProposals() {
  el("proposalList").innerHTML = state.proposals.length ? state.proposals.map((proposal) => {
    const resource = state.resources.find((record) => record.id === proposal.resourceId);
    const need = state.needs.find((record) => record.id === proposal.needId);
    if (!resource || !need) return "";
    return `<article class="proposal-card ${proposal.status === "approved" ? "approved" : ""}">
      <div class="proposal-route"><div><strong>${escapeHtml(resource.institution)}</strong><small>${escapeHtml(resource.name)}</small></div><span>→</span><div><strong>${escapeHtml(need.institution)}</strong><small>${escapeHtml(labelType(need.type))} need</small></div></div>
      <div class="proposal-score"><span>Rule score</span><strong>${formatNumber(proposal.score)}</strong></div>
      <div class="proposal-quantity"><span>Proposed quantity</span><strong>${formatNumber(proposal.quantity)} units</strong></div>
      ${proposal.status === "approved" ? `<span class="status">Approved locally</span>` : `<button class="button button-primary" type="button" data-action="approve-proposal" data-id="${escapeHtml(proposal.id)}">Approve locally</button>`}
      <div class="proposal-footer"><div class="reason-list">${proposal.reasons.map((reason) => `<span>${escapeHtml(reason)}</span>`).join("")}</div><span class="status">${proposal.status === "approved" ? "Human approved · no external side effect" : "Awaiting human approval"}</span></div>
    </article>`;
  }).join("") : emptyState("No allocation proposals", "Add or edit records, then run the deterministic allocation engine.");
}

function renderMetrics() {
  const units = state.resources.reduce((sum, record) => sum + Number(record.quantity || 0), 0);
  const learners = state.needs.reduce((sum, record) => sum + Number(record.verifiedLearners || 0), 0);
  const proposedUnits = state.proposals.reduce((sum, record) => sum + Number(record.quantity || 0), 0);
  const proposedValue = state.proposals.reduce((sum, proposal) => {
    const resource = state.resources.find((record) => record.id === proposal.resourceId);
    return sum + (resource ? Number(resource.replacementValue || 0) * Number(proposal.quantity || 0) : 0);
  }, 0);
  el("metricResources").textContent = formatNumber(state.resources.length);
  el("metricUnits").textContent = `${formatNumber(units)} units available`;
  el("metricNeeds").textContent = formatNumber(state.needs.length);
  el("metricLearners").textContent = `${formatNumber(learners)} learners waiting`;
  el("metricProposals").textContent = formatNumber(state.proposals.length);
  el("metricProposedUnits").textContent = `${formatNumber(proposedUnits)} units reserved`;
  el("metricValue").textContent = formatMoney(proposedValue);
  el("navResourceCount").textContent = state.resources.length;
  el("navNeedCount").textContent = state.needs.length;
  el("navProposalCount").textContent = state.proposals.length;
}

function render() {
  renderResources();
  renderNeeds();
  renderProposals();
  renderMetrics();
}

function openResourceDialog(record) {
  const form = el("resourceForm");
  form.reset();
  form.elements.recordId.value = record?.id || "";
  form.elements.institution.value = record?.institution || "";
  form.elements.type.value = record?.type || "laptop";
  form.elements.quantity.value = record?.quantity || 1;
  form.elements.name.value = record?.name || "";
  form.elements.tags.value = validArray(record?.tags).join(", ");
  form.elements.condition.value = record?.condition || "good";
  form.elements.availableDate.value = record?.availableDate || today();
  form.elements.replacementValue.value = record?.replacementValue ?? 10000;
  form.elements.repairCost.value = record?.repairCost ?? 0;
  form.elements.distanceKm.value = record?.distanceKm ?? 5;
  el("resourceFormError").textContent = "";
  el("resourceDialogTitle").textContent = record ? "Edit resource" : "Add resource";
  el("resourceDialog").showModal();
  form.elements.institution.focus();
}

function openNeedDialog(record) {
  const form = el("needForm");
  form.reset();
  form.elements.recordId.value = record?.id || "";
  form.elements.institution.value = record?.institution || "";
  form.elements.type.value = record?.type || "laptop";
  form.elements.quantity.value = record?.quantity || 1;
  form.elements.tags.value = validArray(record?.tags).join(", ");
  form.elements.urgency.value = record?.urgency || 3;
  form.elements.verifiedLearners.value = record?.verifiedLearners || 1;
  form.elements.requestedAt.value = record?.requestedAt || today();
  el("needFormError").textContent = "";
  el("needDialogTitle").textContent = record ? "Edit need" : "Add need";
  el("needDialog").showModal();
  form.elements.institution.focus();
}

function saveResource(event) {
  event.preventDefault();
  const form = event.currentTarget;
  if (!form.reportValidity()) return;
  const data = Object.fromEntries(new FormData(form));
  const replacementValue = Number(data.replacementValue);
  const repairCost = Number(data.repairCost);
  if (repairCost > replacementValue) {
    el("resourceFormError").textContent = "Repair cost cannot exceed the replacement value.";
    return;
  }
  const record = {id:data.recordId || makeId("res"),institution:data.institution.trim(),type:data.type,name:data.name.trim(),quantity:Number(data.quantity),tags:normalizeTags(data.tags),condition:data.condition,replacementValue,repairCost,distanceKm:Number(data.distanceKm),availableDate:data.availableDate};
  const index = state.resources.findIndex((item) => item.id === record.id);
  if (index >= 0) state.resources[index] = record; else state.resources.push(record);
  invalidateProposals();
  persist();
  el("resourceDialog").close();
  notify(index >= 0 ? "Resource updated. Run allocation again." : "Resource added. It is ready for matching.");
}

function saveNeed(event) {
  event.preventDefault();
  const form = event.currentTarget;
  if (!form.reportValidity()) return;
  const data = Object.fromEntries(new FormData(form));
  const record = {id:data.recordId || makeId("need"),institution:data.institution.trim(),type:data.type,quantity:Number(data.quantity),tags:normalizeTags(data.tags),urgency:Number(data.urgency),verifiedLearners:Number(data.verifiedLearners),requestedAt:data.requestedAt};
  const index = state.needs.findIndex((item) => item.id === record.id);
  if (index >= 0) state.needs[index] = record; else state.needs.push(record);
  invalidateProposals();
  persist();
  el("needDialog").close();
  notify(index >= 0 ? "Need updated. Run allocation again." : "Need added. It is ready for matching.");
}

function eligible(resource, need) {
  if (resource.institution.trim().toLowerCase() === need.institution.trim().toLowerCase()) return false;
  if (resource.type !== need.type || resource.condition === "unsafe") return false;
  if (Number(resource.quantity) <= 0 || Number(need.quantity) <= 0 || Number(need.verifiedLearners) <= 0) return false;
  if (Number(resource.distanceKm) > 100 || Number(resource.replacementValue) <= 0) return false;
  if (Number(resource.repairCost) / Number(resource.replacementValue) > .35) return false;
  const availableTags = new Set(validArray(resource.tags));
  return validArray(need.tags).every((tag) => availableTags.has(tag));
}

function candidateScore(resource, need) {
  const condition = {excellent:20,good:15,repairable:5}[resource.condition] || 0;
  const distance = Math.max(0, 20 - Math.round(Number(resource.distanceKm)));
  const completeness = Number(resource.quantity) >= Number(need.quantity) ? 10 : 5;
  return Number(need.urgency) * 10 + condition + distance + completeness;
}

function runAllocation() {
  const candidates = [];
  for (const resource of state.resources) {
    for (const need of state.needs) {
      if (eligible(resource, need)) candidates.push({resource,need,score:candidateScore(resource,need)});
    }
  }
  candidates.sort((left,right) => right.score-left.score || left.need.requestedAt.localeCompare(right.need.requestedAt) || left.resource.id.localeCompare(right.resource.id) || left.need.id.localeCompare(right.need.id));
  const remainingResources = new Map(state.resources.map((record) => [record.id, Number(record.quantity)]));
  const remainingNeeds = new Map(state.needs.map((record) => [record.id, Math.min(Number(record.quantity),Number(record.verifiedLearners))]));
  const priorStatus = new Map(state.proposals.map((proposal) => [`${proposal.resourceId}:${proposal.needId}`, proposal.status]));
  const proposals = [];
  for (const candidate of candidates) {
    const available = remainingResources.get(candidate.resource.id) || 0;
    const requested = remainingNeeds.get(candidate.need.id) || 0;
    const quantity = Math.min(available, requested);
    if (quantity <= 0) continue;
    remainingResources.set(candidate.resource.id, available - quantity);
    remainingNeeds.set(candidate.need.id, requested - quantity);
    proposals.push({id:`proposal-${candidate.resource.id}-${candidate.need.id}`,resourceId:candidate.resource.id,needId:candidate.need.id,quantity,score:candidate.score,reasons:["compatible type & tags",`${candidate.resource.condition} condition`,`${formatNumber(candidate.resource.distanceKm)} km distance`,`repair ratio ${Math.round((candidate.resource.repairCost/candidate.resource.replacementValue)*100)}%`],status:priorStatus.get(`${candidate.resource.id}:${candidate.need.id}`) || "awaiting_approval",ruleVersion:RULE_VERSION});
  }
  state.proposals = proposals;
  persist();
  el("proposals").scrollIntoView({behavior:"smooth",block:"start"});
  notify(proposals.length ? `${proposals.length} transparent proposal${proposals.length === 1 ? "" : "s"} generated.` : "No eligible matches. Check type, tags, distance, condition, and repair cost.");
}

function handleRecordAction(event) {
  const button = event.target.closest("[data-action]");
  if (!button) return;
  const {action,id} = button.dataset;
  if (action === "edit-resource") openResourceDialog(state.resources.find((record) => record.id === id));
  if (action === "edit-need") openNeedDialog(state.needs.find((record) => record.id === id));
  if (action === "delete-resource") {
    const record = state.resources.find((item) => item.id === id);
    if (record && confirm(`Delete “${record.name}” from this local test workspace?`)) {
      state.resources = state.resources.filter((item) => item.id !== id); invalidateProposals(); persist(); notify("Resource deleted.");
    }
  }
  if (action === "delete-need") {
    const record = state.needs.find((item) => item.id === id);
    if (record && confirm(`Delete the ${record.institution} need from this local test workspace?`)) {
      state.needs = state.needs.filter((item) => item.id !== id); invalidateProposals(); persist(); notify("Need deleted.");
    }
  }
  if (action === "approve-proposal") {
    const proposal = state.proposals.find((item) => item.id === id);
    if (proposal) {proposal.status = "approved"; persist(); notify("Proposal marked approved locally. No external systems were changed.");}
  }
}

function exportState() {
  const blob = new Blob([JSON.stringify({...state,exportedAt:new Date().toISOString()}, null, 2)], {type:"application/json"});
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `equalizeed-test-data-${today()}.json`;
  link.click();
  URL.revokeObjectURL(url);
  notify("JSON backup exported.");
}

async function importState(file) {
  try {
    const incoming = JSON.parse(await file.text());
    if (!Array.isArray(incoming.resources) || !Array.isArray(incoming.needs)) throw new Error("Expected resources and needs arrays.");
    state = {schemaVersion:1,resources:incoming.resources,needs:incoming.needs,proposals:validArray(incoming.proposals)};
    persist();
    notify("Test data imported.");
  } catch (error) {
    notify(`Import failed: ${error.message}`);
  } finally {
    el("importFile").value = "";
  }
}

document.querySelectorAll("[data-open-form]").forEach((button) => button.addEventListener("click", () => button.dataset.openForm === "resource" ? openResourceDialog() : openNeedDialog()));
document.querySelectorAll("[data-close-dialog]").forEach((button) => button.addEventListener("click", () => el(button.dataset.closeDialog).close()));
document.querySelectorAll("dialog").forEach((dialog) => dialog.addEventListener("click", (event) => {if (event.target === dialog) dialog.close();}));
el("resourceForm").addEventListener("submit", saveResource);
el("needForm").addEventListener("submit", saveNeed);
el("resourceList").addEventListener("click", handleRecordAction);
el("needList").addEventListener("click", handleRecordAction);
el("proposalList").addEventListener("click", handleRecordAction);
el("runAllocation").addEventListener("click", runAllocation);
el("exportButton").addEventListener("click", exportState);
el("importButton").addEventListener("click", () => el("importFile").click());
el("importFile").addEventListener("change", (event) => {if (event.target.files[0]) importState(event.target.files[0]);});
el("resetButton").addEventListener("click", () => {if (confirm("Replace all local test records with the sample dataset?")) {state=clone(SAMPLE_STATE);persist();notify("Sample data restored.");}});

render();
