/* MailMind Frontend — Interactive Environment Client */
'use strict';

const API = '';  // same origin

// ── State ──────────────────────────────────────────────────────────────
let currentObs = null;
let selectedLevel = 'medium';
let stageScores = {};

// ── DOM refs ───────────────────────────────────────────────────────────
const $ = id => document.getElementById(id);

const els = {
  resetBtn:         $('reset-btn'),
  stepBtn:          $('step-btn'),
  difficultyBtns:   document.querySelectorAll('.seg-btn'),
  emailIdInput:     $('email-id-input'),
  actionValueInput: $('action-value-input'),
  actionReplyInput: $('action-reply-input'),
  actionValueLabel: $('action-value-label'),
  quickPills:       $('quick-pills'),
  emailSubject:     $('email-subject'),
  emailBody:        $('email-body'),
  emailIdTag:       $('email-id-tag'),
  emailLevelTag:    $('email-level-tag'),
  currentStageLabel:$('current-stage-label'),
  stageDot:         document.querySelector('.stage-dot'),
  scoreNumber:      $('score-number'),
  scoreBar:         $('score-bar'),
  stepsLabel:       $('steps-label'),
  completionPct:    $('completion-pct'),
  pipeline:         $('pipeline'),
  timeline:         $('timeline'),
  envStatus:        $('env-status'),
  responsePanel:    $('response-panel'),
  responseText:     $('response-text'),
  responseScoreVal: $('response-score-val'),
};

// ── Quick-select pill options per stage ────────────────────────────────
const STAGE_PILLS = {
  classify: ['complaint', 'inquiry', 'feedback', 'support', 'billing', 'business', 'security', 'legal'],
  intent:   ['track_order', 'refund_request', 'account_access', 'pricing_info', 'bug_report',
             'upgrade_request', 'partnership', 'data_breach_report', 'gdpr_request',
             'feature_request', 'positive_feedback'],
  priority: ['low', 'medium', 'high', 'urgent'],
  reply:    [],
};

// ── Utilities ──────────────────────────────────────────────────────────
function showToast(msg, type = 'info', duration = 3500) {
  const t = $('toast');
  t.textContent = msg;
  t.className = `toast show ${type}`;
  clearTimeout(t._timer);
  t._timer = setTimeout(() => { t.className = 'toast'; }, duration);
}

async function apiFetch(path, opts = {}) {
  const res = await fetch(API + path, {
    headers: { 'Content-Type': 'application/json' },
    ...opts,
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const err = await res.json();
      detail = err.detail || JSON.stringify(err) || detail;
    } catch (_) {}
    throw new Error(detail);
  }
  return res.json();
}

function fmtScore(v) {
  return typeof v === 'number' ? v.toFixed(4) : '—';
}

function scoreDotClass(score) {
  if (score >= 0.7) return 'success';
  if (score >= 0.3) return 'partial';
  if (score < 0)   return 'penalty';
  return 'fail';
}

function scoreDotIcon(score) {
  if (score >= 0.7) return '✓';
  if (score >= 0.3) return '~';
  if (score < 0)   return '!';
  return '✗';
}

// ── Health check — only checks /health, does NOT call /reset ──────────
async function checkHealth() {
  try {
    await apiFetch('/health');
    els.envStatus.textContent = '● Connected';
    els.envStatus.className = 'badge connected';
  } catch {
    els.envStatus.textContent = '● Offline';
    els.envStatus.className = 'badge';
    setTimeout(checkHealth, 5000);
  }
}

// ── Render observation ─────────────────────────────────────────────────
function renderObservation(obs) {
  currentObs = obs;

  // Email content — always show subject and body
  els.emailSubject.textContent = obs.email_subject || '(no subject)';
  els.emailBody.textContent    = obs.email_body    || '';

  // Tags
  els.emailIdTag.textContent      = obs.email_id   || '—';
  els.emailLevelTag.textContent   = obs.task_level || '—';
  els.emailLevelTag.className     = `email-level-tag ${obs.task_level || ''}`;

  // Stage indicator
  const stage = obs.done ? 'done' : obs.current_stage;
  if (obs.done) {
    els.currentStageLabel.textContent = `Episode complete — ${obs.completed_stages.length} stage(s) done`;
    els.stageDot.className            = 'stage-dot done';
    els.stepBtn.disabled              = true;
    els.stepBtn.style.opacity         = '0.4';
    els.actionValueInput.disabled     = true;
    els.actionReplyInput.disabled     = true;
    els.actionValueInput.style.opacity = '0.4';
    els.actionReplyInput.style.opacity = '0.4';
    els.quickPills.innerHTML          = '';
  } else {
    els.currentStageLabel.textContent  = `Current stage: ${stage.toUpperCase()}`;
    els.stageDot.className             = 'stage-dot active';
    els.stepBtn.disabled               = false;
    els.stepBtn.style.opacity          = '1';
    els.actionValueInput.disabled      = false;
    els.actionReplyInput.disabled      = false;
    els.actionValueInput.style.opacity = '1';
    els.actionReplyInput.style.opacity = '1';
    renderStageUI(stage);
  }

  // Score bar
  const total = obs.total_reward || 0;
  els.scoreNumber.textContent   = fmtScore(total);
  els.scoreBar.style.width      = `${Math.max(0, Math.min(100, total * 100))}%`;
  els.stepsLabel.textContent    = `Step ${obs.step_count} / ${obs.max_steps}`;

  const stagePct = obs.required_stages.length > 0
    ? Math.round((obs.completed_stages.length / obs.required_stages.length) * 100)
    : 0;
  els.completionPct.textContent = `${stagePct}% stages`;

  renderPipeline(obs);
}

function renderStageUI(stage) {
  const isReply = stage === 'reply';
  els.actionValueInput.style.display = isReply ? 'none' : 'block';
  els.actionReplyInput.style.display = isReply ? 'block' : 'none';

  const labels = {
    classify: 'Classification Label',
    intent:   'Intent (snake_case)',
    priority: 'Priority Level',
    reply:    'Professional Response',
  };
  els.actionValueLabel.textContent = labels[stage] || 'Action Value';

  els.actionValueInput.value = '';
  els.actionReplyInput.value = '';

  const pills = STAGE_PILLS[stage] || [];
  els.quickPills.innerHTML = pills.map(p =>
    `<button class="pill" data-value="${p}">${p}</button>`
  ).join('');

  els.quickPills.querySelectorAll('.pill').forEach(btn => {
    btn.addEventListener('click', () => {
      els.actionValueInput.value = btn.dataset.value;
      els.actionValueInput.focus();
    });
  });
}

function renderPipeline(obs) {
  const allStages = obs.required_stages;
  if (!allStages || allStages.length === 0) {
    els.pipeline.innerHTML = '<div class="pipeline-placeholder">No stages defined</div>';
    return;
  }

  els.pipeline.innerHTML = allStages.map(s => {
    const isDone    = obs.completed_stages.includes(s);
    const isCurrent = !obs.done && obs.current_stage === s;
    const score     = stageScores[s];

    let cls = 'pending', icon = '○';
    if (isDone)      { cls = 'complete'; icon = '✓'; }
    else if (isCurrent) { cls = 'active';  icon = '→'; }

    const scoreStr = (isDone && score !== undefined) ? fmtScore(score) : '';

    return `<div class="pipeline-stage ${cls}">
      <span class="pipeline-stage-icon">${icon}</span>
      <span class="pipeline-stage-name">${s}</span>
      ${scoreStr ? `<span class="pipeline-stage-score">${scoreStr}</span>` : ''}
    </div>`;
  }).join('');
}

function addTimelineItem(stepResult, action) {
  const empty = els.timeline.querySelector('.timeline-empty');
  if (empty) empty.remove();

  const obs    = stepResult.observation;
  const reward = stepResult.reward;
  const info   = stepResult.info || {};
  const step   = obs.step_count;

  const dotClass  = reward < 0 ? 'penalty' : scoreDotClass(info.graded_score || 0);
  const dotIcon   = reward < 0 ? '!'       : scoreDotIcon(info.graded_score  || 0);
  const rewardCls = reward > 0 ? 'pos' : reward < 0 ? 'neg' : 'zero';
  const prefix    = reward > 0 ? '+' : '';

  const valueDisplay = action.value.length > 65
    ? action.value.substring(0, 62) + '…'
    : action.value;

  const fullFeedback = info.feedback || '';
  const dashIdx      = fullFeedback.indexOf(' — ');
  const shortFeedback = dashIdx !== -1 ? fullFeedback.substring(0, dashIdx).trim() : fullFeedback;
  const reason        = dashIdx !== -1 ? fullFeedback : '';

  const item = document.createElement('div');
  item.className = 'timeline-item';
  item.innerHTML = `
    <div class="timeline-dot ${dotClass}">${dotIcon}</div>
    <div class="timeline-content">
      <div class="timeline-header">
        <span class="timeline-step">STEP ${step}</span>
        <span class="timeline-action">${action.action_type}</span>
        <span class="timeline-reward ${rewardCls}">${prefix}${fmtScore(reward)}</span>
      </div>
      <div class="timeline-value">${valueDisplay}</div>
      ${shortFeedback ? `<div class="timeline-feedback">${shortFeedback}</div>` : ''}
      ${reason        ? `<div class="timeline-feedback"><strong>Detail:</strong> ${reason}</div>` : ''}
    </div>
  `;
  els.timeline.appendChild(item);
  item.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

// ── Validate email_id format ───────────────────────────────────────────
// Accepts: blank (random), email_001..email_024, or any "email_NNN" format
function validateEmailIdInput(raw) {
  if (!raw) return { ok: true, id: null };      // blank = random, always valid
  const cleaned = raw.trim();
  if (!cleaned) return { ok: true, id: null };
  // Accept any non-empty string — server will validate existence and return clear error
  return { ok: true, id: cleaned };
}

// ── Reset episode ──────────────────────────────────────────────────────
async function resetEpisode() {
  const rawInput = els.emailIdInput.value.trim();
  const { ok, id: emailId } = validateEmailIdInput(rawInput);

  if (!ok) {
    showToast('Please enter a valid Email ID (e.g. email_007) or leave blank for random.', 'error', 4000);
    els.emailIdInput.focus();
    return;
  }

  // Show loading state
  els.resetBtn.disabled   = true;
  els.resetBtn.innerHTML  = '<span class="btn-icon">↻</span> Loading…';

  stageScores = {};
  els.timeline.innerHTML  = '<div class="timeline-empty">No steps yet — submit your first action above</div>';
  els.responsePanel.style.display = 'none';

  try {
    const data = await apiFetch('/reset', {
      method: 'POST',
      body: JSON.stringify({ task_level: selectedLevel, email_id: emailId }),
    });

    renderObservation(data.observation);

    const resolvedLevel = data.observation.task_level || selectedLevel;
    const resolvedId    = data.observation.email_id   || 'random';

    // Update difficulty buttons to reflect actual task level of this email
    els.difficultyBtns.forEach(b => {
      b.classList.toggle('active', b.dataset.level === resolvedLevel);
    });
    selectedLevel = resolvedLevel;

    const msg = emailId
      ? `Loaded ${resolvedId} (${resolvedLevel} task)`
      : `New ${resolvedLevel} episode started`;
    showToast(msg, 'info');

  } catch (e) {
    // Show the server's error message — it contains valid IDs list
    showToast(e.message, 'error', 6000);
  } finally {
    els.resetBtn.disabled  = false;
    els.resetBtn.innerHTML = '<span class="btn-icon">↺</span> New Episode';
  }
}

// ── Submit action ──────────────────────────────────────────────────────
async function submitAction() {
  if (!currentObs || currentObs.done) {
    showToast('Start a new episode first.', 'error');
    return;
  }

  const stage   = currentObs.current_stage;
  const isReply = stage === 'reply';
  const value   = isReply
    ? els.actionReplyInput.value.trim()
    : els.actionValueInput.value.trim();

  if (!value) {
    showToast(`Please enter a ${isReply ? 'response' : 'value'} before submitting.`, 'error');
    (isReply ? els.actionReplyInput : els.actionValueInput).focus();
    return;
  }

  // Validate classify against known labels
  if (stage === 'classify') {
    if (!STAGE_PILLS.classify.includes(value.toLowerCase())) {
      showToast(
        `"${value}" is not a valid classification. Choose one of: ${STAGE_PILLS.classify.join(', ')}`,
        'error', 5000
      );
      return;
    }
  }

  // Validate priority against known levels
  if (stage === 'priority') {
    if (!STAGE_PILLS.priority.includes(value.toLowerCase())) {
      showToast(
        `"${value}" is not a valid priority. Choose one of: ${STAGE_PILLS.priority.join(', ')}`,
        'error', 4000
      );
      return;
    }
  }

  const action = { action_type: stage.toLowerCase(), value };

  try {
    els.stepBtn.disabled  = true;
    els.stepBtn.innerHTML = '<span class="btn-icon">…</span> Submitting';

    const result = await apiFetch('/step', {
      method: 'POST',
      body: JSON.stringify(action),
    });

    const info = result.info || {};
    if (!info.penalty && info.graded_score !== undefined) {
      stageScores[stage] = info.graded_score;
    }

    addTimelineItem(result, action);
    renderObservation(result.observation);

    // Show response preview for reply stage
    if (stage === 'reply' && !info.penalty) {
      els.responsePanel.style.display = '';
      els.responseText.textContent    = value;
      els.responseScoreVal.textContent = fmtScore(info.graded_score || 0);
    }

    const reward = result.reward;
    if (reward < 0) {
      showToast(`Penalty applied: ${info.feedback || 'Invalid action'}`, 'error');
    } else if (result.done) {
      const total = result.observation.total_reward;
      const grade = total >= 0.8 ? 'Excellent' : total >= 0.6 ? 'Good' : total >= 0.4 ? 'Fair' : 'Needs work';
      showToast(`Episode complete! Final score: ${fmtScore(total)} — ${grade}`, 'success', 5000);
    } else {
      const next = result.observation.current_stage;
      showToast(
        `Score: ${fmtScore(info.graded_score || 0)} — Next stage: ${next.toUpperCase()}`,
        'info'
      );
    }

  } catch (e) {
    showToast(`Submission failed: ${e.message}`, 'error');
  } finally {
    if (!currentObs?.done) {
      els.stepBtn.disabled  = false;
      els.stepBtn.style.opacity = '1';
    }
    els.stepBtn.innerHTML = '<span class="btn-icon">→</span> Submit';
  }
}

// ── Event listeners ────────────────────────────────────────────────────
els.resetBtn.addEventListener('click', resetEpisode);
els.stepBtn.addEventListener('click', submitAction);

els.difficultyBtns.forEach(btn => {
  btn.addEventListener('click', () => {
    els.difficultyBtns.forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    selectedLevel = btn.dataset.level;
  });
});

// Enter submits short-form inputs
els.actionValueInput.addEventListener('keydown', e => {
  if (e.key === 'Enter') submitAction();
});

// Cmd/Ctrl+Enter submits reply textarea
els.actionReplyInput.addEventListener('keydown', e => {
  if ((e.metaKey || e.ctrlKey) && e.key === 'Enter') submitAction();
});

// ── Initialise ─────────────────────────────────────────────────────────
// Only check connection — do NOT call /reset on page load
checkHealth();
