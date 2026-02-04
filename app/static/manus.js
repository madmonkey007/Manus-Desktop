// ✅ MANUS.JS LOADED - Version with build mode fix
console.log('🔥 manus.js loaded - build mode recognition fix applied')
const el = (sel, root = document) => root.querySelector(sel)
const els = (sel, root = document) => Array.from(root.querySelectorAll(sel))

const state = {
  sessions: [],
  activeId: null,
  model: 'deepseek-chat',
  useAgent: true,
  autoSave: false,
  agentMode: 'direct'
}

const apiBaseKey = 'manus_api_base'
function getApiBase() {
  const fromWindow = window.MANUS_API_BASE
  const params = new URLSearchParams(window.location.search || '')
  const fromQuery = params.get('api')
  if (fromQuery) {
    localStorage.setItem(apiBaseKey, fromQuery)
  }
  const fromStore = localStorage.getItem(apiBaseKey)
  const base = fromWindow || fromQuery || fromStore || ''
  if (base) return base.replace(/\/+$/, '')
  const { protocol, hostname, port } = window.location
  if (port === '8000') {
    return `${protocol}//${hostname}:8001`
  }
  if (port === '8001') {
    return `${protocol}//${hostname}:${port}`
  }
  return ''
}
function apiUrl(path) {
  if (!path) return path
  if (path.startsWith('http')) return path
  const base = getApiBase()
  if (!base) return path
  return base + (path.startsWith('/') ? path : `/${path}`)
}

function uid() { return Math.random().toString(36).slice(2, 9) }
function save() { localStorage.setItem('manus_sessions', JSON.stringify(state.sessions)) }
function bindToggle(node, handler) {
  if (!node) return
  node.setAttribute('role', 'button')
  node.tabIndex = 0
  node.onclick = handler
  node.onkeydown = (e) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault()
      handler()
    }
  }
}
function scheduleSave() {
  if (state._savePending) return
  state._savePending = true
  setTimeout(() => {
    save()
    state._savePending = false
  }, 300)
}
function load() {
  try { state.sessions = JSON.parse(localStorage.getItem('manus_sessions') || '[]') } catch { state.sessions = [] }
  state.sessions = (state.sessions || []).map(s => ({
    id: s.id || uid(),
    title: s.title || '',
    prompt: s.prompt || '',
    response: s.response || '',
    toolEvents: Array.isArray(s.toolEvents) ? s.toolEvents : [],
    logs: Array.isArray(s.logs) ? s.logs : []
  }))
  state.autoSave = localStorage.getItem('manus_autosave') === 'true'
}

const memoryConfigState = { loaded: false }
const skillsConfigState = { loaded: false }

function setSettingsTab(tabId) {
  els('.settings-tab-btn').forEach(btn => {
    const active = btn.getAttribute('data-tab') === tabId
    btn.classList.toggle('bg-purple-100', active)
    btn.classList.toggle('dark:bg-purple-900/30', active)
    btn.classList.toggle('text-purple-700', active)
    btn.classList.toggle('dark:text-purple-300', active)
    btn.classList.toggle('text-gray-600', !active)
    btn.classList.toggle('dark:text-gray-400', !active)
  })
  els('.settings-panel').forEach(panel => {
    panel.classList.toggle('hidden', panel.id !== `settings-panel-${tabId}`)
  })
  if (tabId === 'general') {
    loadMemoryConfig()
    loadSkillsConfig()
  }
}

function setMemoryStatus(message, isError = false) {
  const status = el('#memory-config-status')
  if (!status) return
  status.textContent = message || ''
  status.classList.toggle('text-red-500', isError)
  status.classList.toggle('dark:text-red-400', isError)
  status.classList.toggle('text-gray-500', !isError)
  status.classList.toggle('dark:text-gray-400', !isError)
}

function readNumber(id, optional = false) {
  const node = el(id)
  if (!node) return optional ? null : 0
  const raw = node.value === '' ? null : Number(node.value)
  if (raw === null || Number.isNaN(raw)) return optional ? null : 0
  return raw
}

function setSkillsStatus(message, isError = false) {
  const status = el('#skills-config-status')
  if (!status) return
  status.textContent = message || ''
  status.classList.toggle('text-red-500', isError)
  status.classList.toggle('dark:text-red-400', isError)
  status.classList.toggle('text-gray-500', !isError)
  status.classList.toggle('dark:text-gray-400', !isError)
}

function parseList(text) {
  return text.split(/\n|,/).map(v => v.trim()).filter(Boolean)
}

function applySkillsConfigToForm(config) {
  if (!config) return
  el('#skills-enabled').checked = !!config.enabled
  el('#skills-directories').value = Array.isArray(config.directories) ? config.directories.join('\n') : ''
  el('#skills-allow').value = Array.isArray(config.allow) ? config.allow.join('\n') : ''
  el('#skills-deny').value = Array.isArray(config.deny) ? config.deny.join('\n') : ''
  el('#skills-ask').value = Array.isArray(config.ask) ? config.ask.join('\n') : ''
}

function collectSkillsConfigFromForm() {
  return {
    enabled: el('#skills-enabled').checked,
    directories: parseList(el('#skills-directories').value),
    allow: parseList(el('#skills-allow').value),
    deny: parseList(el('#skills-deny').value),
    ask: parseList(el('#skills-ask').value)
  }
}

async function loadSkillsConfig() {
  if (skillsConfigState.loaded) return
  setSkillsStatus('加载中...')
  try {
    const res = await fetch(apiUrl('/api/skills/config'))
    const data = await res.json()
    if (data && data.config) {
      applySkillsConfigToForm(data.config)
      skillsConfigState.loaded = true
      setSkillsStatus('已加载')
    } else {
      setSkillsStatus('加载失败', true)
    }
  } catch (e) {
    setSkillsStatus('加载失败', true)
  }
}

async function saveSkillsConfig() {
  setSkillsStatus('保存中...')
  try {
    const payload = collectSkillsConfigFromForm()
    const res = await fetch(apiUrl('/api/skills/config'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    })
    const data = await res.json()
    if (data && data.success) {
      applySkillsConfigToForm(data.config)
      skillsConfigState.loaded = true
      setSkillsStatus('保存成功')
    } else {
      setSkillsStatus(data.error || '保存失败', true)
    }
  } catch (e) {
    setSkillsStatus('保存失败', true)
  }
}

function applyMemoryConfigToForm(config) {
  if (!config) return
  el('#memory-auto').checked = !!config.auto
  el('#memory-max-input-tokens').value = config.max_input_tokens ?? ''
  el('#memory-output-reserve-tokens').value = config.output_reserve_tokens ?? ''
  el('#memory-token-threshold-ratio').value = config.token_threshold_ratio ?? ''
  el('#memory-min-messages-to-compact').value = config.min_messages_to_compact ?? ''
  el('#memory-retain-last-messages').value = config.retain_last_messages ?? ''
  el('#memory-max-summary-tokens').value = config.max_summary_tokens ?? ''
  el('#memory-cooldown-steps').value = config.cooldown_steps ?? ''
  el('#memory-summary-prefix').value = config.summary_prefix ?? ''
  el('#memory-rule-keywords').value = Array.isArray(config.rule_keywords) ? config.rule_keywords.join(', ') : ''
  el('#memory-persist-summary').checked = !!config.persist_summary
  el('#memory-include-persisted-memory').checked = !!config.include_persisted_memory
  el('#memory-filename').value = config.memory_filename ?? ''
  el('#memory-max-persisted-summaries').value = config.max_persisted_summaries ?? ''
  el('#memory-retain-system-messages').checked = !!config.retain_system_messages
  el('#memory-include-plan-snapshot').checked = !!config.include_plan_snapshot
  el('#memory-plan-filename').value = config.plan_filename ?? ''
  el('#memory-plan-max-chars').value = config.plan_max_chars ?? ''
  el('#memory-max-pinned-messages').value = config.max_pinned_messages ?? ''
}

function collectMemoryConfigFromForm() {
  const keywords = el('#memory-rule-keywords').value
    .split(',')
    .map(v => v.trim())
    .filter(Boolean)
  return {
    auto: el('#memory-auto').checked,
    max_input_tokens: readNumber('#memory-max-input-tokens', true),
    output_reserve_tokens: readNumber('#memory-output-reserve-tokens'),
    token_threshold_ratio: readNumber('#memory-token-threshold-ratio'),
    min_messages_to_compact: readNumber('#memory-min-messages-to-compact'),
    retain_last_messages: readNumber('#memory-retain-last-messages'),
    max_summary_tokens: readNumber('#memory-max-summary-tokens'),
    cooldown_steps: readNumber('#memory-cooldown-steps'),
    summary_prefix: el('#memory-summary-prefix').value,
    rule_keywords: keywords.length ? keywords : undefined,
    persist_summary: el('#memory-persist-summary').checked,
    include_persisted_memory: el('#memory-include-persisted-memory').checked,
    memory_filename: el('#memory-filename').value,
    max_persisted_summaries: readNumber('#memory-max-persisted-summaries'),
    retain_system_messages: el('#memory-retain-system-messages').checked,
    include_plan_snapshot: el('#memory-include-plan-snapshot').checked,
    plan_filename: el('#memory-plan-filename').value,
    plan_max_chars: readNumber('#memory-plan-max-chars'),
    max_pinned_messages: readNumber('#memory-max-pinned-messages')
  }
}

async function loadMemoryConfig() {
  if (memoryConfigState.loaded) return
  setMemoryStatus('加载中...')
  try {
    const res = await fetch(apiUrl('/api/memory/config'))
    const data = await res.json()
    if (data && data.config) {
      applyMemoryConfigToForm(data.config)
      memoryConfigState.loaded = true
      setMemoryStatus('已加载')
    } else {
      setMemoryStatus('加载失败', true)
    }
  } catch (e) {
    setMemoryStatus('加载失败', true)
  }
}

async function saveMemoryConfig() {
  setMemoryStatus('保存中...')
  try {
    const payload = collectMemoryConfigFromForm()
    const res = await fetch(apiUrl('/api/memory/config'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    })
    const data = await res.json()
    if (data && data.success) {
      applyMemoryConfigToForm(data.config)
      memoryConfigState.loaded = true
      setMemoryStatus('保存成功')
    } else {
      setMemoryStatus(data.error || '保存失败', true)
    }
  } catch (e) {
    setMemoryStatus('保存失败', true)
  }
}

// Helper function to format time
function formatTime(timestamp) {
  if (!timestamp) return ''
  const now = new Date()
  const time = new Date(timestamp)
  const diff = now - time

  // Less than 1 minute
  if (diff < 60000) return '刚刚'

  // Less than 1 hour
  if (diff < 3600000) {
    const mins = Math.floor(diff / 60000)
    return `${mins}分钟前`
  }

  // Less than 1 day
  if (diff < 86400000) {
    const hours = Math.floor(diff / 3600000)
    return `${hours}小时前`
  }

  // Less than 1 week
  if (diff < 604800000) {
    const days = Math.floor(diff / 86400000)
    return `${days}天前`
  }

  // Format as date
  return time.toLocaleDateString('zh-CN', { month: 'short', day: 'numeric' })
}

// Helper function to get session status
function getSessionStatus(session) {
  if (!session || !session.toolEvents || session.toolEvents.length === 0) {
    return 'pending'
  }

  const lastEvent = session.toolEvents[session.toolEvents.length - 1]
  if (lastEvent.type === 'done' || lastEvent.type === 'step_complete') {
    return 'completed'
  }

  return 'running'
}

// Helper function to get session icon
// 使用统一的文档图标表示历史记录
function getSessionIcon(session) {
  return 'description' // 统一的文档图标
}

// Helper function to group sessions by date
function groupSessionsByDate(sessions) {
  const groups = {}
  const now = new Date()
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime()
  const yesterday = today - 86400000
  const thisWeek = today - 604800000

  sessions.forEach(session => {
    const sessionTime = session.timestamp || (session.toolEvents && session.toolEvents[0]?.timestamp)
    if (!sessionTime) {
      const groupName = '更早'
      if (!groups[groupName]) groups[groupName] = []
      groups[groupName].push(session)
      return
    }

    const time = new Date(sessionTime).getTime()
    let groupName

    if (time >= today) {
      groupName = '今天'
    } else if (time >= yesterday) {
      groupName = '昨天'
    } else if (time >= thisWeek) {
      groupName = '本周'
    } else {
      groupName = '更早'
    }

    if (!groups[groupName]) groups[groupName] = []
    groups[groupName].push(session)
  })

  return groups
}

function renderSidebar() {
  const list = el('.session-list')
  list.innerHTML = ''

  // Group sessions by date
  const groups = groupSessionsByDate(state.sessions)

  // 显示"全部任务"分组
  const allSessions = state.sessions
  if (allSessions.length > 0) {
    // Add group header
    const groupHeader = document.createElement('div')
    groupHeader.className = 'session-group-header'
    groupHeader.textContent = '全部任务'
    list.appendChild(groupHeader)
  }

  // Add all sessions
  allSessions.forEach(s => {
      const item = document.createElement('div')
      const isActive = s.id === state.activeId
      const status = getSessionStatus(s)
      const icon = getSessionIcon(s)

      item.className = 'session-item' + (isActive ? ' active' : '') + (s.pinned ? ' pinned' : '')

      // Session icon
      const iconDiv = document.createElement('div')
      iconDiv.className = 'session-item-icon'
      iconDiv.innerHTML = `<span class="material-symbols-outlined" style="font-size: 18px">${icon}</span>`
      item.appendChild(iconDiv)

      // Content container
      const contentDiv = document.createElement('div')
      contentDiv.className = 'session-item-content'

      // Title
      const titleDiv = document.createElement('div')
      titleDiv.className = 'session-item-title'
      titleDiv.textContent = s.title || s.prompt?.slice(0, 50) || '未命名任务'
      contentDiv.appendChild(titleDiv)

      // Meta information
      const metaDiv = document.createElement('div')
      metaDiv.className = 'session-item-meta'

      // Time
      const timeDiv = document.createElement('span')
      timeDiv.className = 'session-item-time'
      timeDiv.textContent = formatTime(s.timestamp || (s.toolEvents && s.toolEvents[0]?.timestamp))
      metaDiv.appendChild(timeDiv)

      contentDiv.appendChild(metaDiv)
      item.appendChild(contentDiv)

      // Actions (only show on hover)
      const actionsDiv = document.createElement('div')
      actionsDiv.className = 'session-item-actions'

      // More button (...)
      const moreBtn = document.createElement('button')
      moreBtn.className = 'session-item-action'
      moreBtn.innerHTML = '<span class="material-symbols-outlined" style="font-size: 18px">more_horiz</span>'
      moreBtn.title = '更多操作'
      actionsDiv.appendChild(moreBtn)

      item.appendChild(actionsDiv)

      // Dropdown menu (append after actions but hidden)
      const dropdown = document.createElement('div')
      dropdown.className = 'session-item-dropdown'

      // Pin/Unpin menu item
      const pinItem = document.createElement('div')
      pinItem.className = 'session-item-dropdown-item'
      if (!s.pinned) {
        pinItem.innerHTML = '<span class="material-symbols-outlined" style="font-size: 18px">push_pin</span><span>置顶</span>'
        pinItem.onclick = (e) => {
          e.stopPropagation()
          s.pinned = true
          dropdown.classList.remove('show')
          renderSidebar()
        }
      } else {
        pinItem.innerHTML = '<span class="material-symbols-outlined" style="font-size: 18px; color: #d97706">push_pin</span><span>取消置顶</span>'
        pinItem.onclick = (e) => {
          e.stopPropagation()
          s.pinned = false
          dropdown.classList.remove('show')
          renderSidebar()
        }
      }
      dropdown.appendChild(pinItem)

      // Delete menu item
      const deleteItem = document.createElement('div')
      deleteItem.className = 'session-item-dropdown-item danger'
      deleteItem.innerHTML = '<span class="material-symbols-outlined" style="font-size: 18px">delete</span><span>删除</span>'
      deleteItem.onclick = (e) => {
        e.stopPropagation()
        dropdown.classList.remove('show')

        // 使用自定义弹窗
        const modal = el('#delete-confirm-modal')
        const cancelBtn = el('#cancel-delete-btn')
        const confirmBtn = el('#confirm-delete-btn')

        if (modal) {
          // 清除旧的事件监听器（通过克隆节点）
          const newCancelBtn = cancelBtn.cloneNode(true)
          const newConfirmBtn = confirmBtn.cloneNode(true)
          cancelBtn.parentNode.replaceChild(newCancelBtn, cancelBtn)
          confirmBtn.parentNode.replaceChild(newConfirmBtn, confirmBtn)

          modal.classList.remove('hidden')

          // 关闭弹窗
          const closeDialog = () => {
            modal.classList.add('hidden')
          }

          // 取消按钮
          newCancelBtn.addEventListener('click', () => {
            closeDialog()
          })

          // 确认删除按钮
          newConfirmBtn.addEventListener('click', () => {
            state.sessions = state.sessions.filter(session => session.id !== s.id)
            if (state.activeId === s.id) {
              state.activeId = state.sessions.length > 0 ? state.sessions[0].id : null
            }
            save()
            renderSidebar()
            if (state.activeId) renderAll()
            closeDialog()
          })
        }
      }
      dropdown.appendChild(deleteItem)

      item.appendChild(dropdown)

      // Toggle dropdown on more button click
      moreBtn.onclick = (e) => {
        e.stopPropagation()
        // Close all other dropdowns and reset their z-index
        document.querySelectorAll('.session-item-dropdown.show').forEach(d => {
          if (d !== dropdown) {
            d.classList.remove('show')
            d.closest('.session-item').style.zIndex = '1'
          }
        })

        const isShowing = dropdown.classList.toggle('show')
        // Raise z-index when showing dropdown
        item.style.zIndex = isShowing ? '100' : '1'
      }

      // Close dropdown when clicking outside
      const closeDropdown = (e) => {
        if (!item.contains(e.target)) {
          dropdown.classList.remove('show')
          item.style.zIndex = '1'
        }
      }
      document.addEventListener('click', closeDropdown)

      // Cleanup event listener when item is removed
      item.addEventListener('DOMNodeRemoved', () => {
        document.removeEventListener('click', closeDropdown)
      })

      // Click to select session
      item.onclick = (e) => {
        // Don't trigger if clicked on action buttons or dropdown
        if (e.target.closest('.session-item-action') || e.target.closest('.session-item-dropdown')) return

        console.log('Clicked session:', s.id, 'Data:', s)
        state.activeId = s.id
        renderAll()
        console.log('Active after render:', getActive())
      }

      list.appendChild(item)
    })

  // If no sessions, show empty state
  if (state.sessions.length === 0) {
    const emptyState = document.createElement('div')
    emptyState.className = 'text-center py-8 px-4'
    emptyState.innerHTML = `
      <div class="material-symbols-outlined text-4xl text-gray-300 mb-2">history</div>
      <p class="text-sm text-gray-400">暂无历史记录</p>
      <p class="text-xs text-gray-300 mt-1">创建一个新任务开始吧</p>
    `
    list.appendChild(emptyState)
  }
}

function getActive() {
  return state.sessions.find(s => s.id === state.activeId)
}

function stableStringify(value) {
  if (value === null || typeof value !== 'object') return JSON.stringify(value)
  if (Array.isArray(value)) return `[${value.map(stableStringify).join(',')}]`
  const keys = Object.keys(value).sort()
  return `{${keys.map(k => `${JSON.stringify(k)}:${stableStringify(value[k])}`).join(',')}}`
}

function pruneToolEvents(session) {
  if (!session || !Array.isArray(session.toolEvents)) return;
  const maxOther = 800;
  const planningTypes = new Set(['phases_init', 'phase_next', 'phase_update', 'step_complete']);
  const otherIndices = [];
  session.toolEvents.forEach((ev, idx) => {
    if (!planningTypes.has(ev.type)) otherIndices.push(idx);
  });
  if (otherIndices.length <= maxOther) return;
  const keepOther = new Set(otherIndices.slice(otherIndices.length - maxOther));
  session.toolEvents = session.toolEvents.filter((ev, idx) => planningTypes.has(ev.type) || keepOther.has(idx));
  if (session._seenEventKeys && session._seenEventKeys.size > maxOther * 3) {
    session._seenEventKeys = new Set();
  }
}

function processSteps(events) {
  const steps = [];
  let currentStep = null;

  events.forEach(ev => {
    if (ev.type === 'step') {
      if (currentStep) currentStep.status = 'done';

      // Default to empty title, will be filled by next thought/activate event
      let stepTitle = "";

      currentStep = {
        index: ev.current,
        total: ev.total,
        status: 'running',
        title: stepTitle,
        items: []
      };
      steps.push(currentStep);
    } else if (ev.type === 'thought') {
      // 只有在已经存在步骤时才添加思考，不创建新步骤
      if (currentStep) {
        currentStep.items.push({ type: 'thought', content: ev.content });

        // Set title from thought content if empty
        if (!currentStep.title) {
          const match = ev.content.match(/我(将|会|要|正在)(.+?)[。，\n]/);
          if (match && match[2]) {
            currentStep.title = match[2].substring(0, 30) + (match[2].length > 30 ? '...' : '');
          } else {
            // Fallback if regex doesn't match
            currentStep.title = ev.content.substring(0, 30) + (ev.content.length > 30 ? '...' : '');
          }
        }
      }

    } else if (ev.type === 'activate') {
      // 只有在已经存在步骤时才添加工具，不创建新步骤
      if (currentStep) {
        currentStep.items.push({
          type: 'tool',
          name: ev.tool,
          args: '',
          result: '',
          done: false
        });
        // Set title from tool name if empty
        if (!currentStep.title) {
          currentStep.title = `执行工具：${ev.tool}`;
        }
      }
    } else if (ev.type === 'args') {
      if (currentStep) {
        // Find last tool
        const tools = currentStep.items.filter(i => i.type === 'tool');
        if (tools.length) tools[tools.length - 1].args = ev.args;
      }
    } else if (ev.type === 'done') {
      if (currentStep) {
        const tools = currentStep.items.filter(i => i.type === 'tool');
        if (tools.length) {
          const tool = tools[tools.length - 1];
          tool.result = ev.result;
          tool.done = true;
        }
      }
    }
  });

  return steps;
}

function getInitialThought(events) {
  if (!Array.isArray(events)) return ''
  const thoughts = events
    .filter(ev => ev && ev.type === 'thought' && ev.initial && ev.content)
    .map(ev => ev.content.trim())
    .filter(Boolean)
  return thoughts.length ? thoughts.join('\n\n') : ''
}

function buildPlanningTree(events) {
  const phases = [];
  const phaseMap = new Map();
  let currentPhaseNum = null;
  let currentStepNum = 1;
  let initialThought = '';
  let hasPlanning = false;
  const initialThoughts = [];
  const pendingEvents = [];
  const pendingInitialThoughts = [];
  let phasesInitSeen = false;
  let projectThought = '';

  const ensurePhase = (phaseData) => {
    if (!phaseData) return null;
    const num = phaseData.num;
    if (phaseMap.has(num)) {
      const existing = phaseMap.get(num);
      if (phaseData.title) existing.title = phaseData.title;
      if (phaseData.status) existing.status = phaseData.status;
      if (Array.isArray(phaseData.steps)) {
        const steps = phaseData.steps.map(st => ({
          num: st.num,
          text: st.text,
          completed: !!st.completed,
          events: (existing.steps?.find(es => es.num === st.num)?.events) || []
        }));
        existing.steps = steps;
      }
      return existing;
    }
    const phase = {
      num: phaseData.num,
      title: phaseData.title || `Phase ${phaseData.num}`,
      status: phaseData.status || 'pending',
      steps: (phaseData.steps || []).map(st => ({
        num: st.num,
        text: st.text,
        completed: !!st.completed,
        events: []
      }))
    };
    phases.push(phase);
    phaseMap.set(phase.num, phase);
    return phase;
  };

  const buildProjectThought = () => {
    const ordered = [...phases].sort((a, b) => a.num - b.num);
    const titles = ordered.map(p => p.title).filter(Boolean);
    if (!titles.length) return '';
    const first = titles[0];
    const rest = titles.slice(1);
    let text = `我将围绕以下阶段推进：${titles.join('、')}。`;
    if (first) {
      text += `当前先完成“${first}”`;
      if (rest.length) text += `，再依次推进后续阶段。`;
      else text += `。`;
    }
    return text;
  };

  const applyStepComplete = (ev) => {
    const phase = currentPhaseNum ? phaseMap.get(currentPhaseNum) : null;
    if (!phase) return;
    const stepNum = ev.step || currentStepNum;
    let step = phase.steps.find(s => s.num === stepNum);
    if (!step) {
      step = { num: stepNum, text: `步骤 ${stepNum}`, completed: true, events: [] };
      phase.steps.push(step);
    } else {
      step.completed = true;
    }
    currentStepNum = stepNum + 1;
  };

  const applyEventToCurrentStep = (ev) => {
    const phase = currentPhaseNum ? phaseMap.get(currentPhaseNum) : null;
    if (!phase) return;
    let step = phase.steps.find(s => s.num === currentStepNum);
    if (!step) {
      step = { num: currentStepNum, text: `步骤 ${currentStepNum}`, completed: false, events: [] };
      phase.steps.push(step);
    }
    if (ev.type === 'thought') {
      step.events.push({ type: 'thought', content: ev.content });
    } else if (ev.type === 'activate') {
      const last = step.events[step.events.length - 1];
      if (last && last.type === 'tool' && last.name === ev.tool && !last.args && !last.result && !last.done) {
        last.count = (last.count || 1) + 1;
        return;
      }
      step.events.push({ type: 'tool', name: ev.tool, args: '', result: '', done: false, count: 1 });
    } else if (ev.type === 'args') {
      const tools = step.events.filter(i => i.type === 'tool');
      if (tools.length) tools[tools.length - 1].args = ev.args;
    } else if (ev.type === 'done') {
      const tools = step.events.filter(i => i.type === 'tool');
      if (tools.length) {
        const tool = tools[tools.length - 1];
        tool.result = ev.result;
        tool.done = true;
      }
    }
  };

  const flushPendingEvents = () => {
    if (!hasPlanning || !pendingEvents.length) return;
    const buffered = pendingEvents.splice(0, pendingEvents.length);
    buffered.forEach(ev => {
      if (ev.type === 'step_complete') {
        applyStepComplete(ev);
      } else if (ev.type === 'thought' || ev.type === 'activate' || ev.type === 'args' || ev.type === 'done') {
        applyEventToCurrentStep(ev);
      }
    });
  };

  events.forEach(ev => {
    if (ev.type === 'phases_init' && Array.isArray(ev.phases)) {
      hasPlanning = true;
      phasesInitSeen = true;
      phases.length = 0;
      phaseMap.clear();
      ev.phases.forEach(p => ensurePhase(p));
      projectThought = buildProjectThought();
      const runningPhase = phases.find(p => p.status === 'running');
      currentPhaseNum = runningPhase ? runningPhase.num : phases[0]?.num || null;
      currentStepNum = 1;
      flushPendingEvents();
      return;
    }

    if (ev.type === 'phase_next' && ev.phase) {
      hasPlanning = true;
      const nextPhase = ensurePhase(ev.phase);
      if (!projectThought) projectThought = buildProjectThought();
      if (nextPhase) {
        nextPhase.status = 'running';
        currentPhaseNum = nextPhase.num;
        currentStepNum = 1;
      }
      flushPendingEvents();
      return;
    }

    if (ev.type === 'phase_update') {
      hasPlanning = true;
      if (ev.phase_data) {
        ensurePhase(ev.phase_data);
        if (!projectThought) projectThought = buildProjectThought();
        const updated = phaseMap.get(ev.phase_data.num);
        if (updated && ev.phase_data.status) updated.status = ev.phase_data.status;
        if (updated && updated.status === 'completed' && currentPhaseNum === updated.num) {
          const next = phases.find(p => p.num > updated.num);
          currentPhaseNum = next ? next.num : currentPhaseNum;
          currentStepNum = 1;
        }
      } else if (ev.phase) {
        const phase = phaseMap.get(ev.phase);
        if (phase && ev.status) phase.status = ev.status;
      }
      flushPendingEvents();
      return;
    }

    if (ev.type === 'step_complete') {
      if (!hasPlanning && !phasesInitSeen) {
        pendingEvents.push(ev);
        return;
      }
      hasPlanning = true;
      applyStepComplete(ev);
      return;
    }

    if (ev.type === 'thought' && ev.initial) {
      if (!hasPlanning && !phasesInitSeen) {
        pendingEvents.push(ev);
        if (ev.content) pendingInitialThoughts.push(ev.content);
        return;
      }
      if (ev.content) initialThoughts.push(ev.content);
      return;
    }

    if (ev.type === 'thought' || ev.type === 'activate' || ev.type === 'args' || ev.type === 'done') {
      if (!hasPlanning && !phasesInitSeen) {
        pendingEvents.push(ev);
        return;
      }
      if (!hasPlanning) return;
      applyEventToCurrentStep(ev);
    }
  });

  if (projectThought) {
    initialThought = projectThought;
  } else if (!hasPlanning && pendingInitialThoughts.length) {
    initialThought = pendingInitialThoughts.map(v => v.trim()).filter(Boolean).join('\n\n');
  } else {
    initialThought = initialThoughts.map(v => v.trim()).filter(Boolean).join('\n\n');
  }
  return { phases, initialThought, hasPlanning, currentPhaseNum, currentStepNum };
}

function extractGeneratedFiles(toolEvents) {
  const files = [];
  if (!toolEvents) return files;

  toolEvents.forEach(ev => {
    if (ev.result && ev.result.includes('File created successfully at:')) {
      const match = ev.result.match(/File created successfully at:\s*(.+)/);
      if (match && match[1]) {
        const fullPath = match[1].trim();
        let displayPath = fullPath;
        let fileName = fullPath.split(/[/\\]/).pop();

        if (fullPath.includes('workspace')) {
          const parts = fullPath.split('workspace');
          if (parts.length > 1) displayPath = 'workspace' + parts[1];
        }

        files.push({ name: fileName, path: displayPath });
      }
    }
  });

  return files;
}

function buildTaskSummary(session) {
  const planning = buildPlanningTree(session.toolEvents || []);
  const phases = planning.phases || [];
  let totalSteps = 0;
  let completedSteps = 0;
  phases.forEach(phase => {
    totalSteps += phase.steps.length;
    completedSteps += phase.steps.filter(step => step.completed).length;
  });
  const totalPhases = phases.length;
  const completedPhases = phases.filter(p => p.status === 'completed').length;
  const progressLine = totalPhases
    ? `阶段完成 ${completedPhases}/${totalPhases}，步骤完成 ${completedSteps}/${totalSteps}`
    : '未检测到阶段数据';
  const files = extractGeneratedFiles(session.toolEvents);
  const fileList = files.length
    ? files.map(file => `${file.name} (${file.path})`).join('\n')
    : '未生成文件';
  const tools = new Set();
  (session.toolEvents || []).forEach(ev => {
    if (ev.type === 'activate' && ev.tool) tools.add(ev.tool);
    if (ev.type === 'tool' && ev.name) tools.add(ev.name);
  });
  const toolList = tools.size ? Array.from(tools).join('、') : '无';
  const prompt = session.prompt ? session.prompt.trim() : '未提供';
  return [
    `项目概述：${prompt}`,
    `进度摘要：${progressLine}`,
    `关键产出：\n${fileList}`,
    `执行概览：${toolList}`
  ].join('\n');
}

function finalizePlanningIfNeeded(session) {
  if (!session || session._planFinalized) return;
  const planning = buildPlanningTree(session.toolEvents || []);
  if (!planning.hasPlanning || !planning.phases.length) return;
  planning.phases.forEach(phase => {
    const steps = (phase.steps || []).map(st => ({ num: st.num, text: st.text, completed: true }));
    session.toolEvents.push({
      type: 'phase_update',
      phase_data: { num: phase.num, title: phase.title, status: 'completed', steps }
    });
  });
  session._planFinalized = true;
}

function renderResults() {
  const s = getActive()

  const convo = el('#chat-messages')
  const tools = el('#tools')
  const logs = el('#logs')

  if (!s) {
    console.log('No active session, showing welcome')
    convo.innerHTML = `
      <div class="welcome-message">
        <h2>你好，我是 Manus</h2>
        <p>我可以帮你完成各种任务，从编写代码到搜索信息。</p>
      </div>`
    if (tools) tools.innerHTML = ''
    if (logs) logs.innerHTML = ''
    return
  }

  console.log('renderResults - activeId:', state.activeId, 'session:', s)
  if (!s.expandedSteps) s.expandedSteps = new Set();
  if (s.thinkingExpanded === undefined) s.thinkingExpanded = false;
  console.log('Rendering session data:', { prompt: s.prompt, response: s.response, toolEvents: s.toolEvents?.length })

  convo.innerHTML = ''
  if (tools) tools.innerHTML = ''
  if (logs) logs.innerHTML = ''

  const isSessionIncomplete = !!s.prompt && !s.response && (!s.toolEvents || s.toolEvents.length === 0) && (!s.logs || s.logs.length === 0)

  if (s.prompt) {
    const m = document.createElement('div')
    m.className = 'message user'

    const content = document.createElement('div');
    content.className = 'message-content';
    content.textContent = s.prompt;

    m.appendChild(content);
    convo.appendChild(m)
  }

  if (isSessionIncomplete) {
    const warning = document.createElement('div')
    warning.className = 'message assistant'
    warning.style.cssText = 'padding: 12px 20px; background: #fff3cd; border-radius: 20px; border-left: 3px solid #ffc107; margin: 12px 0; font-size: 14px; color: #856404;'

    const msg = document.createElement('div');
    msg.className = 'message-content';
    msg.innerHTML = `<strong>会话数据不完整</strong><br>这个任务可能在执行过程中被中断，AI的回复和执行记录没有保存。<br><br>建议：重新执行此任务以获取完整结果。`;

    warning.appendChild(msg)
    convo.appendChild(warning)
  }

  if (!s.response && s._pendingResponse) {
    const m = document.createElement('div')
    m.className = 'message assistant'

    const content = document.createElement('div');
    content.className = 'message-content loading-dots';
    content.textContent = '正在处理';

    m.appendChild(content);
    convo.appendChild(m)
  }

  const planning = buildPlanningTree(s.toolEvents || []);
  const isPlanComplete = !planning.hasPlanning || planning.phases.every(p => p.status === 'completed');
  const logsDone = s.logs && s.logs.some(l => l.includes('执行完成') || l.includes('Agent run completed') || l.includes('任务已完成'));
  const isTaskDone = (s._taskDone || logsDone) && isPlanComplete;
  if (s.response && (isTaskDone || s._responseKind === 'error')) {
    const m = document.createElement('div')
    m.className = 'message assistant'

    const content = document.createElement('div');
    content.className = 'message-content response-message';
    const responseBody = document.createElement('div');
    responseBody.className = 'response-body';
    const responseText = document.createElement('div');
    responseText.className = 'response-text';

    if (isTaskDone && typeof marked !== 'undefined') {
      responseText.innerHTML = marked.parse(s.response);
    } else {
      responseText.innerHTML = s.response.replace(/\n/g, '<br>');
      responseText.style.whiteSpace = 'pre-wrap';
      responseText.style.wordBreak = 'break-word';
    }

    responseBody.appendChild(responseText);
    content.appendChild(responseBody);

    m.appendChild(content);
    convo.appendChild(m)

    const generatedFiles = extractGeneratedFiles(s.toolEvents);
    if (generatedFiles.length > 0) {
      const filesCard = document.createElement('div');
      filesCard.className = 'generated-files-card';

      const filesHeader = document.createElement('div');
      filesHeader.className = 'files-card-header';
      filesHeader.innerHTML = `
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/>
          <polyline points="14 2 14 8 20 8"/>
        </svg>
        <span>生成的文件 (${generatedFiles.length})</span>
      `;
      filesCard.appendChild(filesHeader);

      const filesList = document.createElement('div');
      filesList.className = 'files-list';

      generatedFiles.forEach(file => {
        const fileItem = document.createElement('div');
        fileItem.className = 'file-item';
        fileItem.innerHTML = `
          <div class="file-icon">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M13 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/>
              <polyline points="13 2 13 9 20 9"/>
            </svg>
          </div>
          <div class="file-info">
            <div class="file-name">${file.name}</div>
            <div class="file-path">${file.path}</div>
          </div>
        `;
        filesList.appendChild(fileItem);
      });

      filesCard.appendChild(filesList);
      convo.appendChild(filesCard);
    }
  }

  if (planning.hasPlanning && planning.phases.length > 0) {
    if (!s.expandedPhases) s.expandedPhases = new Set();
    if (!s.expandedPhaseSteps) s.expandedPhaseSteps = new Set();
    if (!s.thinkingExpanded) s.thinkingExpanded = false;

    const processWrapper = document.createElement('div');
    processWrapper.className = 'process-wrapper planning-wrapper';

    if (planning.initialThought) {
      const thoughtBlock = document.createElement('div');
      thoughtBlock.className = 'thought-block';

      const thoughtHeader = document.createElement('div');
      thoughtHeader.className = 'thought-header';
      const thoughtContentId = `thought-content-${s.id || 'active'}`;
      thoughtHeader.setAttribute('aria-label', '思考过程');
      thoughtHeader.setAttribute('aria-expanded', s.thinkingExpanded ? 'true' : 'false');
      thoughtHeader.setAttribute('aria-controls', thoughtContentId);
      thoughtHeader.innerHTML = `
            <div style="display:flex;align-items:center;gap:8px">
                <svg width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M13 6.75C13 4.14831 10.7836 2 8 2C5.2164 2 3 4.14831 3 6.75C3 8.22815 3.71089 9.55442 4.83789 10.4297C5.14832 10.6707 5.47707 10.9539 5.74219 11.3115L6.25195 12H9.74805L10.2578 11.3115C10.5229 10.9539 10.8517 10.6707 11.1621 10.4297C12.2891 9.55442 13 8.22815 13 6.75ZM14 6.75C14 8.56029 13.1275 10.1697 11.7754 11.2197C11.4899 11.4414 11.2458 11.6587 11.0615 11.9072L10.5518 12.5957C10.3631 12.8501 10.0648 13 9.74805 13H6.25195C5.93524 13 5.63686 12.8501 5.44824 12.5957L4.93848 11.9072C4.75423 11.6587 4.51014 11.4414 4.22461 11.2197C2.87253 10.1697 2 8.56029 2 6.75C2 3.5527 4.70847 1 8 1C11.2915 1 14 3.5527 14 6.75Z" fill="#1A1A1A"></path><path fill-rule="evenodd" clip-rule="evenodd" d="M11 6.5C11 5.91262 10.7013 5.28334 10.209 4.79102C9.71666 4.29869 9.08738 4 8.5 4C8.22386 4 8 3.77614 8 3.5C8 3.22386 8.22386 3 8.5 3C9.41262 3 10.2833 3.45131 10.916 4.08398C11.5487 4.71666 12 5.58738 12 6.5C12 6.77614 11.7761 7 11.5 7C11.2239 7 11 6.77614 11 6.5Z" fill="#1A1A1A"></path><path d="M9.5 14C9.77614 14 10 14.2239 10 14.5C10 14.7761 9.77614 15 9.5 15H6.5C6.22386 15 6 14.7761 6 14.5C6 14.2239 6.22386 14 6.5 14H9.5Z" fill="#1A1A1A"></path></svg>
                <span>思考过程</span>
            </div>
            <div class="toggle-btn">
               <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="width:16px;height:16px;">
                <polyline points="${s.thinkingExpanded ? '18 15 12 9 6 15' : '6 9 12 15 18 9'}"></polyline>
               </svg>
            </div>`;
      const thoughtContent = document.createElement('div');
      thoughtContent.className = 'thought-content';
      thoughtContent.id = thoughtContentId;
      thoughtContent.textContent = planning.initialThought;

      if (s.thinkingExpanded) {
        thoughtContent.classList.add('expanded');
      }

      bindToggle(thoughtHeader, () => {
        s.thinkingExpanded = !s.thinkingExpanded;
        renderResults();
      });

      thoughtBlock.appendChild(thoughtHeader);
      thoughtBlock.appendChild(thoughtContent);
      processWrapper.appendChild(thoughtBlock);
    }

    const phaseContainer = document.createElement('div');
    phaseContainer.className = 'phase-container';

    const orderedPhases = [...planning.phases].sort((a, b) => a.num - b.num);
    const phaseCompletion = orderedPhases.map(phase => {
      if (phase.status === 'completed') return true;
      if (phase.steps && phase.steps.length > 0) return phase.steps.every(step => step.completed);
      return false;
    });
    const firstIncompleteIndex = phaseCompletion.findIndex(done => !done);

    orderedPhases.forEach((phase, index) => {
      const displayStatus = phaseCompletion[index]
        ? 'completed'
        : index === firstIncompleteIndex
          ? 'running'
          : 'pending';
      if (displayStatus === 'pending') return;
      const phaseItem = document.createElement('div');
      phaseItem.className = 'phase-item';
      if (displayStatus === 'running') phaseItem.classList.add('is-running');
      if (displayStatus === 'completed') phaseItem.classList.add('is-completed');
      if (s.expandedPhases.has(phase.num)) {
        phaseItem.classList.add('expanded');
      }

      const completedSteps = phase.steps.filter(st => st.completed).length;
      const totalSteps = phase.steps.length;

      let phaseIcon = '<div class="icon-pending"></div>';
      if (displayStatus === 'completed') phaseIcon = `<div class="icon-check-wrapper"><svg width="10" height="10" color="white" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg></div>`;
      if (displayStatus === 'running') phaseIcon = `<div class="icon-loading"></div>`;

      const phaseHeader = document.createElement('div');
      phaseHeader.className = 'phase-header';
      const phaseLabel = `${phase.title}`;
      phaseHeader.setAttribute('aria-label', phaseLabel);
      phaseHeader.setAttribute('aria-expanded', s.expandedPhases.has(phase.num) ? 'true' : 'false');
      phaseHeader.setAttribute('aria-controls', `phase-${phase.num}-body`);
      phaseHeader.innerHTML = `
                <div class="phase-status">${phaseIcon}</div>
                <div class="phase-title">
                    <span class="phase-title-text">${phase.title}</span>
                    <span class="phase-stats">
                      <span class="stat-badge">${completedSteps}/${totalSteps} steps</span>
                      <span class="stat-badge">${displayStatus === 'completed' ? '已完成' : displayStatus === 'running' ? '进行中' : '待执行'}</span>
                    </span>
                </div>
                <div class="toggle-btn">
                   <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="width:16px;height:16px;">
                    <polyline points="${s.expandedPhases.has(phase.num) ? '18 15 12 9 6 15' : '6 9 12 15 18 9'}"></polyline>
                   </svg>
                </div>
            `;

      const phaseBody = document.createElement('div');
      phaseBody.className = 'phase-body';
      phaseBody.id = `phase-${phase.num}-body`;

      phase.steps.forEach(step => {
        const stepKey = `${phase.num}:${step.num}`;
        const stepItem = document.createElement('div');
        stepItem.className = 'phase-step-item';
        if (step.completed) stepItem.classList.add('is-completed');
        if (s.expandedPhaseSteps.has(stepKey)) {
          stepItem.classList.add('expanded');
        }

        const isStepRunning = phase.status === 'running' && planning.currentPhaseNum === phase.num && planning.currentStepNum === step.num;
        let stepIcon = '<div class="icon-pending"></div>';
        if (step.completed) stepIcon = `<div class="icon-check-wrapper"><svg width="10" height="10" color="white" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg></div>`;
        if (!step.completed && isStepRunning) stepIcon = `<div class="icon-loading"></div>`;
        if (isStepRunning) stepItem.classList.add('is-running');

        const stepHeader = document.createElement('div');
        stepHeader.className = 'phase-step-header';
        const stepLabel = step.text || `步骤 ${step.num}`;
        stepHeader.setAttribute('aria-label', `第${phase.num}阶段 · ${stepLabel}`);
        stepHeader.setAttribute('aria-expanded', s.expandedPhaseSteps.has(stepKey) ? 'true' : 'false');
        stepHeader.setAttribute('aria-controls', `phase-${phase.num}-step-${step.num}-body`);
        stepHeader.innerHTML = `
                    <div class="phase-step-status">${stepIcon}</div>
                    <div class="phase-step-title">
                        <span class="phase-step-title-text">${step.text || `步骤 ${step.num}`}</span>
                    </div>
                    <div class="toggle-btn">
                       <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="width:14px;height:14px;">
                        <polyline points="${s.expandedPhaseSteps.has(stepKey) ? '18 15 12 9 6 15' : '6 9 12 15 18 9'}"></polyline>
                       </svg>
                    </div>
                `;

        const stepBody = document.createElement('div');
        stepBody.className = 'phase-step-body';
        stepBody.id = `phase-${phase.num}-step-${step.num}-body`;

        step.events.forEach(item => {
          if (item.type === 'thought') {
            const div = document.createElement('div');
            div.className = 'step-thought';
            div.innerHTML = `
                <div class="item-label">思考</div>
                <div style="display:flex;gap:10px;align-items:flex-start">
                    <svg style="width:14px;height:14px;color:#888;flex-shrink:0;margin-top:2px" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2a7 7 0 0 1 7 7c0 2.38-1.19 4.47-3 5.74V17a2 2 0 0 1-2 2H10a2 2 0 0 1-2-2v-2.26C6.19 13.47 5 11.38 5 9a7 7 0 0 1 7-7z"></path><path d="M9 21h6"></path></svg>
                    <span>${item.content}</span>
                </div>
            `;
            stepBody.appendChild(div);
          } else if (item.type === 'tool') {
            const toolDiv = document.createElement('div');
            toolDiv.className = 'step-tool';
            const th = document.createElement('div');
            th.className = 'step-tool-header';
            const toolCount = item.count && item.count > 1 ? ` ×${item.count}` : '';
            th.innerHTML = `
                <div style="display:flex;align-items:center;gap:6px">
                    <svg style="width:14px;height:14px;color:#666" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"></path></svg>
                    <span>${item.name}${toolCount}</span>
                </div>
                <span class="tool-label">行动</span>`;
            toolDiv.appendChild(th);

            if (item.args) {
              const argsDiv = document.createElement('div');
              argsDiv.className = 'step-tool-content';
              argsDiv.textContent = `Args: ${item.args}`;
              toolDiv.appendChild(argsDiv);
            }

            if (item.result) {
              const resDiv = document.createElement('div');
              resDiv.className = 'step-tool-content';
              resDiv.style.borderTop = '1px solid #eee';

              let content = item.result;
              if (content.startsWith("Observed output of cmd")) {
                const parts = content.split('executed:\n');
                if (parts.length > 1) content = parts.slice(1).join('executed:\n').trim();
              }
              if (content.includes("Here's the result of running `cat -n`")) {
                const lines = content.split('\n');
                const startIndex = lines.findIndex(l => l.includes("Here's the result of running `cat -n`"));
                if (startIndex !== -1 && startIndex < lines.length - 1) {
                  content = lines.slice(startIndex + 1).join('\n').trim();
                }
              }

              resDiv.textContent = `Result:\n${content}`;
              toolDiv.appendChild(resDiv);
            }
            stepBody.appendChild(toolDiv);
          }
        });

        bindToggle(stepHeader, () => {
          if (s.expandedPhaseSteps.has(stepKey)) {
            s.expandedPhaseSteps.delete(stepKey);
          } else {
            s.expandedPhaseSteps.add(stepKey);
          }
          renderResults();
        });

        stepItem.appendChild(stepHeader);
        stepItem.appendChild(stepBody);
        phaseBody.appendChild(stepItem);
      });

      bindToggle(phaseHeader, () => {
        if (s.expandedPhases.has(phase.num)) {
          s.expandedPhases.delete(phase.num);
        } else {
          s.expandedPhases.add(phase.num);
        }
        renderResults();
      });

      phaseItem.appendChild(phaseHeader);
      phaseItem.appendChild(phaseBody);
      phaseContainer.appendChild(phaseItem);
    });

    const existingProcess = convo.querySelector('.process-wrapper');
    if (existingProcess) {
      existingProcess.remove();
    }
    if (planning.initialThought) {
      processWrapper.appendChild(phaseContainer);
    }
    const assistantMsg = convo.querySelector('.message.assistant');
    if (assistantMsg) {
      convo.insertBefore(processWrapper, assistantMsg);
    } else {
      convo.appendChild(processWrapper);
    }
  } else {
    const recentEvents = (s.toolEvents || []).slice(-50);
    if (recentEvents.length) {
      const steps = processSteps(recentEvents);
      if (steps.length > 0) {
        const processWrapper = document.createElement('div');
        processWrapper.className = 'process-wrapper';

        const globalThought = getInitialThought(s.toolEvents || []);
        if (globalThought) {
          const thoughtBlock = document.createElement('div');
          thoughtBlock.className = 'thought-block';

          const thoughtHeader = document.createElement('div');
          thoughtHeader.className = 'thought-header';
          // Use SVG for thinking icon (lightbulb style as requested) and wireframe toggle
          thoughtHeader.innerHTML = `
            <div style="display:flex;align-items:center;gap:8px">
                <svg width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M13 6.75C13 4.14831 10.7836 2 8 2C5.2164 2 3 4.14831 3 6.75C3 8.22815 3.71089 9.55442 4.83789 10.4297C5.14832 10.6707 5.47707 10.9539 5.74219 11.3115L6.25195 12H9.74805L10.2578 11.3115C10.5229 10.9539 10.8517 10.6707 11.1621 10.4297C12.2891 9.55442 13 8.22815 13 6.75ZM14 6.75C14 8.56029 13.1275 10.1697 11.7754 11.2197C11.4899 11.4414 11.2458 11.6587 11.0615 11.9072L10.5518 12.5957C10.3631 12.8501 10.0648 13 9.74805 13H6.25195C5.93524 13 5.63686 12.8501 5.44824 12.5957L4.93848 11.9072C4.75423 11.6587 4.51014 11.4414 4.22461 11.2197C2.87253 10.1697 2 8.56029 2 6.75C2 3.5527 4.70847 1 8 1C11.2915 1 14 3.5527 14 6.75Z" fill="#1A1A1A"></path><path fill-rule="evenodd" clip-rule="evenodd" d="M11 6.5C11 5.91262 10.7013 5.28334 10.209 4.79102C9.71666 4.29869 9.08738 4 8.5 4C8.22386 4 8 3.77614 8 3.5C8 3.22386 8.22386 3 8.5 3C9.41262 3 10.2833 3.45131 10.916 4.08398C11.5487 4.71666 12 5.58738 12 6.5C12 6.77614 11.7761 7 11.5 7C11.2239 7 11 6.77614 11 6.5Z" fill="#1A1A1A"></path><path d="M9.5 14C9.77614 14 10 14.2239 10 14.5C10 14.7761 9.77614 15 9.5 15H6.5C6.22386 15 6 14.7761 6 14.5C6 14.2239 6.22386 14 6.5 14H9.5Z" fill="#1A1A1A"></path></svg>
                <span>思考过程</span>
            </div>
            <div class="toggle-btn">
               <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="width:16px;height:16px;">
                <polyline points="${s.thinkingExpanded ? '18 15 12 9 6 15' : '6 9 12 15 18 9'}"></polyline>
               </svg>
            </div>`;
          const thoughtContent = document.createElement('div');
          thoughtContent.className = 'thought-content';
          thoughtContent.textContent = globalThought;

          if (s.thinkingExpanded) {
            thoughtContent.classList.add('expanded');
          }

          bindToggle(thoughtHeader, () => {
            s.thinkingExpanded = !s.thinkingExpanded;
            console.log('thinkingExpanded', s.thinkingExpanded);
            renderResults();
          });

          thoughtBlock.appendChild(thoughtHeader);
          thoughtBlock.appendChild(thoughtContent);
          processWrapper.appendChild(thoughtBlock);
        }

        const stepsContainer = document.createElement('div');
        stepsContainer.className = 'steps-container';

        // Check if the last step is effectively done based on status
        let lastStatus = 'running';

        // Check explicit status events
        if (s.logs && s.logs.some(l => l.includes('执行完成') || l.includes('Agent run completed') || l.includes('任务已完成'))) {
          lastStatus = 'done';
        }
        // Check if we have a final response
        if (s.response && s.response.length > 0) {
          lastStatus = 'done';
        }

        // Heuristic: If connection closed but we have token usage stats, it's likely done
        if (lastStatus !== 'done' && s.logs && s.logs.length > 0) {
          const lastLog = s.logs[s.logs.length - 1];
          // Check for token usage in the last few logs
          const hasTokenUsage = s.logs.slice(-3).some(l => l.includes('Token usage:'));
          const hasDisconnect = s.logs.some(l => l.includes('连接已断开'));

          if (hasDisconnect || (hasTokenUsage && s.response)) {
            lastStatus = 'done';
          }
        }

        steps.forEach((step, idx) => {
          const stepItem = document.createElement('div');
          stepItem.className = 'step-item';

          // Fix: Explicitly check for done status to ensure completion icon renders
          // If a step has a result or next step exists, it's done.
          let isStepDone = step.status === 'done';
          if (idx < steps.length - 1) isStepDone = true;
          else if (lastStatus === 'done') isStepDone = true;

          // Additional check: if the step has items (tools/thoughts) and we are not in the last step, it's likely done.
          if (idx < steps.length - 1 && step.items.length > 0) isStepDone = true;

          // 3. Apply expanded class based on user's persistent Set
          if (s.expandedSteps.has(idx)) {
            stepItem.classList.add('expanded');
          }

          // 统计工具和思考次数
          const toolCount = step.items.filter(i => i.type === 'tool').length;
          const thinkCount = step.items.filter(i => i.type === 'thought').length;

          // SVG Icons (Dynamic based on state)
          let iconHtml = '';
          if (isStepDone) {
            iconHtml = `<div class="icon-check-wrapper"><svg width="10" height="10" color="white" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg></div>`;
            // Override title for the last completed step
            if (idx === steps.length - 1 && lastStatus === 'done') {
              step.title = "任务完成";
            }
          } else {
            // Explicitly ensure loading icon is rendered for running steps
            iconHtml = `<div class="icon-loading"></div>`;
          }

          // 添加 Phase 标识（在步骤上方）
          const phaseLabel = document.createElement('div');
          phaseLabel.className = 'step-phase-label';
          phaseLabel.innerHTML = `<span class="phase-tag">Phase ${idx + 1}</span>`;
          stepItem.appendChild(phaseLabel);

          const toolBadge = toolCount > 0 ? `<span class="stat-badge tool-badge"><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"></path></svg><span>${toolCount}</span></span>` : '';
          const thinkBadge = thinkCount > 0 ? `<span class="stat-badge think-badge"><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2a7 7 0 0 1 7 7c0 2.38-1.19 4.47-3 5.74V17a2 2 0 0 1-2 2H10a2 2 0 0 1-2-2v-2.26C6.19 13.47 5 11.38 5 9a7 7 0 0 1 7-7z"></path><path d="M9 21h6"></path></svg><span>${thinkCount}</span></span>` : '';

          const stepHeader = document.createElement('div');
          stepHeader.className = 'step-header';
          stepHeader.innerHTML = `
                <div class="step-status">${iconHtml}</div>
                <div class="step-title">
                    <span class="step-title-text">${step.title}</span>
                    <span class="step-stats">${toolBadge}${thinkBadge}</span>
                </div>
                <div class="toggle-btn">
                   <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="width:16px;height:16px;">
                    <polyline points="${s.expandedSteps.has(idx) ? '18 15 12 9 6 15' : '6 9 12 15 18 9'}"></polyline>
                   </svg>
                </div>
            `;

          const stepBody = document.createElement('div');
          stepBody.className = 'step-body';

          // Render items inside step
          step.items.forEach((item, i) => {
            // Skip the very first thought if we showed it in the global block
            if (idx === 0 && i === 0 && item.type === 'thought') return;

            if (item.type === 'thought') {
              const div = document.createElement('div');
              div.className = 'step-thought';
              // Use innerHTML to include icon and text structure
              div.innerHTML = `
                <div class="item-label">思考</div>
                <div style="display:flex;gap:10px;align-items:flex-start">
                    <svg style="width:14px;height:14px;color:#888;flex-shrink:0;margin-top:2px" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2a7 7 0 0 1 7 7c0 2.38-1.19 4.47-3 5.74V17a2 2 0 0 1-2 2H10a2 2 0 0 1-2-2v-2.26C6.19 13.47 5 11.38 5 9a7 7 0 0 1 7-7z"></path><path d="M9 21h6"></path></svg>
                    <span>${item.content}</span>
                </div>
            `;
              stepBody.appendChild(div);
            } else if (item.type === 'tool') {
              const toolDiv = document.createElement('div');
              toolDiv.className = 'step-tool';

              const th = document.createElement('div');
              th.className = 'step-tool-header';
              // Use SVG for tool icon
              th.innerHTML = `
                <div style="display:flex;align-items:center;gap:6px">
                    <svg style="width:14px;height:14px;color:#666" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"></path></svg>
                    <span>${item.name}</span>
                </div>
                <span class="tool-label">行动</span>`;
              toolDiv.appendChild(th);

              if (item.args) {
                const argsDiv = document.createElement('div');
                argsDiv.className = 'step-tool-content';
                argsDiv.textContent = `Args: ${item.args}`;
                toolDiv.appendChild(argsDiv);
              }

              if (item.result) {
                const resDiv = document.createElement('div');
                resDiv.className = 'step-tool-content';
                resDiv.style.borderTop = '1px solid #eee';

                let content = item.result;
                // Clean up result (same logic as before)
                if (content.startsWith("Observed output of cmd")) {
                  const parts = content.split('executed:\n');
                  if (parts.length > 1) content = parts.slice(1).join('executed:\n').trim();
                }
                if (content.includes("Here's the result of running `cat -n`")) {
                  const lines = content.split('\n');
                  const startIndex = lines.findIndex(l => l.includes("Here's the result of running `cat -n`"));
                  if (startIndex !== -1 && startIndex < lines.length - 1) {
                    content = lines.slice(startIndex + 1).join('\n').trim();
                  }
                }

                resDiv.textContent = `Result:\n${content}`;
                toolDiv.appendChild(resDiv);

                // File link logic
                if (item.result.includes('File created successfully at:')) {
                  const match = item.result.match(/File created successfully at:\s*(.+)/);
                  if (match && match[1]) {
                    const fullPath = match[1].trim();
                    let displayPath = fullPath.split(/[/\\]/).pop();
                    if (fullPath.includes('workspace')) {
                      const parts = fullPath.split('workspace');
                      if (parts.length > 1) displayPath = parts[1].replace(/^[/\\]/, '');
                    }
                    const link = document.createElement('div');
                    link.style.cssText = 'padding:8px;background:#e6fffa;color:#2c7a7b;font-size:11px;cursor:pointer;border-top:1px solid #b2f5ea';
                    link.innerHTML = `Generated: ${displayPath}`;
                    link.onclick = () => {
                      const editorPanel = document.querySelector('#panel-editor');
                      if (editorPanel && !editorPanel.classList.contains('expanded')) editorPanel.querySelector('.toggle').click();
                      document.querySelector('#file-path').value = displayPath;
                      document.querySelector('#file-load').click();
                    };
                    toolDiv.appendChild(link);
                  }
                }
              }
              stepBody.appendChild(toolDiv);
            }
          });

          // Toggle logic
          bindToggle(stepHeader, () => {
            if (s.expandedSteps.has(idx)) {
              s.expandedSteps.delete(idx);
            } else {
              s.expandedSteps.add(idx);
            }
            console.log('expandedSteps', Array.from(s.expandedSteps));
            renderResults();
          });

          stepItem.appendChild(stepHeader);
          stepItem.appendChild(stepBody);
          stepsContainer.appendChild(stepItem);
        });

        // Clear previous process wrapper if exists to avoid duplication
        const existingProcess = convo.querySelector('.process-wrapper');
        if (existingProcess) {
          existingProcess.remove();
        }

        processWrapper.appendChild(stepsContainer);
        // Insert process wrapper BEFORE the assistant message (response)
        const assistantMsg = convo.querySelector('.message.assistant');
        if (assistantMsg) {
          convo.insertBefore(processWrapper, assistantMsg);
        } else {
          convo.appendChild(processWrapper);
        }
      }
    }
  }

  // Auto scroll chat
  if (convo) {
    convo.scrollTop = convo.scrollHeight
  }

  // Render tools in sidebar (keep existing logic)
  if (tools) {
    (s.toolEvents || []).forEach(ev => {
      const card = document.createElement('div')
      card.className = 'tool-event'
      const name = document.createElement('div')
      name.className = 'name'
      if (ev.type === 'activate') { name.textContent = `激活工具：${ev.tool}` }
      if (ev.type === 'args') { name.textContent = '工具入参' }
      if (ev.type === 'done') { name.textContent = `工具完成：${ev.tool}` }
      card.appendChild(name)
      if (ev.args) {
        const pre = document.createElement('div')
        pre.className = 'args'
        pre.textContent = ev.args
        card.appendChild(pre)
      }
      if (ev.result) {
        const pre = document.createElement('div')
        pre.className = 'result'
        pre.textContent = ev.result
        card.appendChild(pre)
      }
      tools.appendChild(card)
    })
  }

  // Render logs
  if (logs && s.logs && s.logs.length) {
    logs.textContent = s.logs.join('\n')
    // Auto scroll logs
    const panelContent = logs.parentElement
    if (panelContent) panelContent.scrollTop = panelContent.scrollHeight
  }
}

function renderAll() { renderSidebar(); renderResults() }

async function callChat(prompt) {
  const body = {
    model: state.model,
    messages: [{ role: 'user', content: prompt }],
    max_tokens: 512,
    temperature: 0
  }
  const res = await fetch(apiUrl('/chat/completions'), {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body)
  })
  const data = await res.json()
  if (data.choices && data.choices[0] && data.choices[0].message) {
    return data.choices[0].message.content
  }
  return JSON.stringify(data)
}

async function callManus(prompt) {
  const res = await fetch(apiUrl('/manus/run'), {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ prompt })
  })
  const data = await res.json()
  return data
}

async function autoSaveResult(s) {
  if (state.autoSave && s.response) {
    const filename = `output_${Date.now()}.md`
    await fetch(apiUrl('/fs/write'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ path: filename, content: s.response })
    })
    s.logs.push(`\n[自动保存] 已保存结果到 ${filename}`)
    scheduleSave()
    renderResults()
  }
}

function bindUI() {
  // 侧边栏收起/展开功能
  const toggleBtn = el('#toggle-sidebar')  // 收起按钮
  const expandBtn = el('#expand-sidebar')  // 展开按钮
  const sidebarLogo = el('#sidebar-logo') // Logo
  const sidebar = el('#sidebar')
  const newTaskBtn = el('#new')            // 新建任务按钮
  const historyBtn = el('#history-btn')    // 历史记录按钮
  const profileBtn = el('#my-profile-btn') // 设置按钮
  const profileAvatar = el('#profile-avatar') // 头像
  const profileSettingsIcon = el('#profile-settings-icon') // 设置图标
  const sessionList = el('.session-list')  // 会话列表

  // 收起侧边栏
  if (toggleBtn && sidebar) {
    console.log('绑定收起按钮事件')
    toggleBtn.onclick = (e) => {
      e.preventDefault()
      e.stopPropagation()
      console.log('点击收起按钮')

      // 添加收起类名
      sidebar.classList.add('collapsed')

      // 设置宽度为 64px
      sidebar.style.width = '64px'
      sidebar.style.minWidth = '64px'
      sidebar.style.maxWidth = '64px'

      // 隐藏 logo 和收起按钮
      if (sidebarLogo) sidebarLogo.style.display = 'none'
      toggleBtn.style.display = 'none'

      // 显示展开按钮
      if (expandBtn) expandBtn.style.display = 'flex'

      // 隐藏会话列表
      if (sessionList) sessionList.style.display = 'none'

      // 收起新建任务按钮为图标模式
      if (newTaskBtn) {
        newTaskBtn.style.padding = '12px'
        newTaskBtn.style.margin = '8px'
        newTaskBtn.style.minWidth = '48px'
        newTaskBtn.style.justifyContent = 'center'
        // 让外层容器也居中
        const newTaskParent = newTaskBtn.parentElement
        if (newTaskParent) {
          newTaskParent.style.display = 'flex'
          newTaskParent.style.justifyContent = 'center'
        }
        // 隐藏文字
        const textSpan = newTaskBtn.querySelector('span:not(.material-symbols-outlined)')
        if (textSpan) textSpan.style.display = 'none'
      }

      // 显示历史记录按钮
      if (historyBtn) {
        historyBtn.style.display = 'flex'
      }

      // 收起设置按钮为图标模式
      if (profileBtn) {
        profileBtn.style.padding = '12px'
        profileBtn.style.margin = '8px'
        profileBtn.style.marginTop = 'auto' // 推到底部
        profileBtn.style.minWidth = '48px'
        profileBtn.style.justifyContent = 'center'
        // 让父容器也居中并推到底部
        const profileParent = profileBtn.parentElement
        if (profileParent) {
          profileParent.style.display = 'flex'
          profileParent.style.justifyContent = 'center'
          profileParent.style.marginTop = 'auto'
          profileParent.style.borderTop = 'none'
          profileParent.style.padding = '0'
        }
        // 隐藏头像，显示设置图标
        if (profileAvatar) profileAvatar.style.display = 'none'
        if (profileSettingsIcon) profileSettingsIcon.style.display = 'flex'
        // 隐藏文字
        const flex1Div = profileBtn.querySelector('.flex-1')
        if (flex1Div) flex1Div.style.display = 'none'
      }

      console.log('侧边栏已收起')
    }
  } else {
    console.error('未找到收起按钮 #toggle-sidebar 或侧边栏')
  }

  // 展开侧边栏
  if (expandBtn && sidebar) {
    console.log('绑定展开按钮事件')
    expandBtn.onclick = (e) => {
      e.preventDefault()
      e.stopPropagation()
      console.log('点击展开按钮')

      // 移除收起类名
      sidebar.classList.remove('collapsed')

      // 恢复宽度为 260px
      sidebar.style.width = '260px'
      sidebar.style.minWidth = '260px'
      sidebar.style.maxWidth = '260px'

      // 显示 logo 和收起按钮，隐藏展开按钮
      if (sidebarLogo) sidebarLogo.style.display = 'flex'
      toggleBtn.style.display = 'flex'
      expandBtn.style.display = 'none'

      // 显示会话列表
      if (sessionList) sessionList.style.display = ''

      // 恢复新建任务按钮
      if (newTaskBtn) {
        newTaskBtn.style.padding = ''
        newTaskBtn.style.margin = ''
        newTaskBtn.style.minWidth = ''
        newTaskBtn.style.justifyContent = ''
        // 恢复外层容器样式
        const newTaskParent = newTaskBtn.parentElement
        if (newTaskParent) {
          newTaskParent.style.display = ''
          newTaskParent.style.justifyContent = ''
        }
        const textSpan = newTaskBtn.querySelector('span:not(.material-symbols-outlined)')
        if (textSpan) textSpan.style.display = ''
      }

      // 隐藏历史记录按钮
      if (historyBtn) {
        historyBtn.style.display = 'none'
      }

      // 恢复设置按钮
      if (profileBtn) {
        profileBtn.style.padding = ''
        profileBtn.style.margin = ''
        profileBtn.style.minWidth = ''
        profileBtn.style.justifyContent = ''
        // 恢复父容器样式
        const profileParent = profileBtn.parentElement
        if (profileParent) {
          profileParent.style.display = ''
          profileParent.style.justifyContent = ''
          profileParent.style.marginTop = ''
          profileParent.style.borderTop = ''
          profileParent.style.padding = ''
        }
        // 显示头像，恢复设置图标位置
        if (profileAvatar) profileAvatar.style.display = 'flex'
        if (profileSettingsIcon) profileSettingsIcon.style.display = ''
        const flex1Div = profileBtn.querySelector('.flex-1')
        if (flex1Div) flex1Div.style.display = ''
      }

      console.log('侧边栏已展开')
    }
  } else {
    console.error('未找到展开按钮 #expand-sidebar 或侧边栏')
  }

  // Resizer Logic
  const resizer = el('#resizer');
  const infoColumn = el('#info-column');
  let isResizing = false;

  if (resizer) {
    resizer.onmousedown = (e) => {
      e.preventDefault();
      isResizing = true;
      resizer.classList.add('resizing');
      document.body.style.cursor = 'col-resize';
    };

    document.onmousemove = (e) => {
      if (!isResizing) return;
      const rightEdge = document.body.clientWidth;
      const newWidth = rightEdge - e.clientX;
      // Min 300px, Max 90% of screen
      if (newWidth > 300 && newWidth < rightEdge * 0.9) {
        infoColumn.style.width = newWidth + 'px';
      }
    };

    document.onmouseup = () => {
      if (isResizing) {
        isResizing = false;
        resizer.classList.remove('resizing');
        document.body.style.cursor = 'default';
      }
    };
  }

  const vmPanel = el('#vm-panel')
  const closeVmPanel = el('#close-vm-panel')
  const openVmPanel = () => {
    if (!vmPanel) return
    vmPanel.classList.remove('w-0')
    vmPanel.classList.remove('hidden')
  }
  const hideVmPanel = () => {
    if (!vmPanel) return
    vmPanel.classList.add('w-0')
    vmPanel.classList.remove('expanded')
    vmPanel.style.width = ''
  }
  if (closeVmPanel) closeVmPanel.onclick = hideVmPanel

  // Tab Switching Logic
  const setActiveTab = (tabId) => {
    openVmPanel()
    els('.tab-btn').forEach(b => {
      const active = b.getAttribute('data-tab') === tabId
      b.classList.toggle('active', active)
    })
    els('.tab-pane').forEach(p => {
      const active = p.id === `tab-${tabId}`
      p.classList.toggle('active', active)
      p.classList.toggle('hidden', !active)
    })
  }
  els('.tab-btn').forEach(btn => {
    btn.onclick = () => setActiveTab(btn.getAttribute('data-tab'))
  })
  const initialPane = el('.tab-pane.active')
  const initialTab = initialPane ? initialPane.id.replace('tab-', '') : 'editor'
  setActiveTab(initialTab)

  // VNC Toggle Logic
  const btnVNC = el('#vnc-connect');
  if (btnVNC) {
    btnVNC.onclick = () => {
      const vncFrame = el('#vnc-frame');
      const previewFrame = el('#preview-frame');
      const btn = el('#vnc-connect');

      if (vncFrame.style.display === 'none') {
        vncFrame.style.display = 'block';
        previewFrame.style.display = 'none';
        btn.classList.add('active'); // Maybe style this later
        btn.textContent = 'Web';
        // Ensure VNC iframe has correct src (reload to connect if needed)
        if (!vncFrame.src || vncFrame.src === 'about:blank') {
          vncFrame.src = 'http://localhost:6080/vnc.html?autoconnect=true&resize=scale';
        }
      } else {
        vncFrame.style.display = 'none';
        previewFrame.style.display = 'block';
        btn.classList.remove('active');
        btn.textContent = 'VNC';
      }
    };
  }

  const settingsModal = el('#settings-modal')
  const openSettings = el('#my-profile-btn')
  const closeSettings = el('#close-settings')
  if (openSettings && settingsModal) {
    openSettings.onclick = () => {
      settingsModal.classList.remove('hidden')
      memoryConfigState.loaded = false
      skillsConfigState.loaded = false
      setSettingsTab('general')
    }
  }
  if (closeSettings && settingsModal) {
    closeSettings.onclick = () => settingsModal.classList.add('hidden')
    settingsModal.onclick = (e) => {
      if (e.target === settingsModal) settingsModal.classList.add('hidden')
    }
  }
  els('.settings-tab-btn').forEach(btn => {
    btn.onclick = () => setSettingsTab(btn.getAttribute('data-tab'))
  })
  const memorySaveBtn = el('#memory-config-save')
  if (memorySaveBtn) memorySaveBtn.onclick = saveMemoryConfig
  const skillsSaveBtn = el('#skills-config-save')
  if (skillsSaveBtn) skillsSaveBtn.onclick = saveSkillsConfig

  el('#new').onclick = () => {
    // 检查是否已存在空白任务（没有prompt或response的任务）
    const existingEmptyTask = state.sessions.find(s =>
      (!s.prompt || s.prompt === '') && (!s.response || s.response === '')
    )
    if (existingEmptyTask) {
      // 切换到现有的空白任务
      state.activeId = existingEmptyTask.id
      save(); renderAll()
      return
    }

    // 创建新的空白任务
    const id = uid()
    const sess = { id, title: '新任务', prompt: '', response: '', toolEvents: [], logs: [] }
    state.sessions.unshift(sess)
    state.activeId = id
    save(); renderAll()
  }

  // Initial fetch models
  (async () => {
    try {
      const r = await fetch(apiUrl('/api/llm/models'));
      if (!r.ok) return;
      const contentType = r.headers.get('content-type') || '';
      if (!contentType.includes('application/json')) return;
      const data = await r.json();
      // Wait for DOM
      if (document.readyState === 'loading') {
        await new Promise(r => document.addEventListener('DOMContentLoaded', r));
      }
      const sel = el('#model');
      const models = (data && (data.data || data.models)) || [];
      if (sel && models.length) {
        sel.innerHTML = '';
        models.forEach(m => {
          const modelId = m.id || m.model || m.key;
          if (!modelId) return;
          const opt = document.createElement('option');
          opt.value = modelId;
          opt.textContent = modelId;
          opt.selected = modelId === state.model;
          sel.appendChild(opt);
        });
        // If current model not in list, add it
        if (!models.find(m => (m.id || m.model || m.key) === state.model)) {
          const opt = document.createElement('option');
          opt.value = state.model;
          opt.textContent = state.model;
          opt.selected = true;
          sel.appendChild(opt);
        }
      }
    } catch (e) { console.error('Failed to fetch models', e) }
  })();

  const runTask = async (mode) => {
    const prompt = el('#prompt').value.trim()
    if (!prompt) return

    // Create new session if current is empty or has response
    let s = getActive()
    if (!s || s.response || s.prompt) {
      const id = uid()
      s = { id, title: prompt.slice(0, 32), prompt, response: '', toolEvents: [], logs: [] }
      state.sessions.unshift(s)
      state.activeId = id
    } else {
      s.prompt = prompt
      s.title = prompt.slice(0, 32)
    }

    // Clear input
    el('#prompt').value = ''
    s.response = ''
    s._rawAnswer = ''
    s._responseKind = null
    s._pendingResponse = true
    s._taskDone = false
    save(); renderAll()

    const btnSend = el('#runStream')
    let idleTimer = null
    // Set running state
    if (btnSend) {
      btnSend.classList.add('stop')
      btnSend.title = "停止生成"
      const sendIcon = btnSend.querySelector('.icon-send-arrow')
      const stopIcon = btnSend.querySelector('.icon-stop-square')
      if (sendIcon) sendIcon.classList.add('hidden')
      if (stopIcon) stopIcon.classList.remove('hidden')
      // Update onclick to stop
      btnSend.onclick = () => stopTask()
    }

    // Define stop handler
    window._currentES = null;
    const stopTask = () => {
      if (window._currentES) {
        window._currentES.close();
        window._currentES = null;
        s.logs.push('\n[用户中断]');
        s._pendingResponse = false
        scheduleSave()
        renderResults();
      }
      if (idleTimer) {
        clearInterval(idleTimer)
        idleTimer = null
      }
      resetButton();
    }

    const resetButton = () => {
      if (btnSend) {
        btnSend.classList.remove('stop');
        btnSend.title = "发送";
        btnSend.disabled = false;
        const sendIcon = btnSend.querySelector('.icon-send-arrow')
        const stopIcon = btnSend.querySelector('.icon-stop-square')
        if (sendIcon) sendIcon.classList.remove('hidden')
        if (stopIcon) stopIcon.classList.add('hidden')
        btnSend.onclick = () => runTask('stream');
      }
    }

    try {
      // Always use stream mode as default
      const useStream = true

      if (useStream) {
        s.logs = ['正在流式运行...']; renderResults()
        const agentMode = state.agentMode || 'direct'
        const es = new EventSource(apiUrl(`/manus/run_sse?prompt=${encodeURIComponent(prompt)}&mode=${encodeURIComponent(agentMode)}`))
        window._currentES = es;
        let lastEventAt = Date.now()
        let sseEnded = false
        const idleTimeoutMs = 120000
        idleTimer = setInterval(() => {
          if (!s._pendingResponse) {
            clearInterval(idleTimer)
            idleTimer = null
            return
          }
          if (Date.now() - lastEventAt > idleTimeoutMs) {
            if (window._currentES) {
              window._currentES.close()
              window._currentES = null
            }
            s._pendingResponse = false
            s.logs.push('⚠️ 长时间未收到后端事件，请检查后端服务或网络后重试。')
            if (!s.response) {
              s.response = '连接超时，请检查后端服务或网络后重试。'
              s._responseKind = 'error'
            }
            scheduleSave()
            renderResults()
            resetButton()
            clearInterval(idleTimer)
            idleTimer = null
          }
        }, 5000)

        es.onmessage = (e) => {
          try {
            const data = JSON.parse(e.data)
            lastEventAt = Date.now()
            if (data.type === 'tool_event') {
              // Extract payload if it exists (new format), otherwise use data itself (fallback)
              const event = data.payload || data;
              const eventKey = stableStringify(event);
              if (!s._seenEventKeys) s._seenEventKeys = new Set();
              if (!s._seenEventKeys.has(eventKey)) {
                s._lastToolEventKey = eventKey;
                s._seenEventKeys.add(eventKey);
                s.toolEvents.push(event);
                pruneToolEvents(s)
              }
              scheduleSave()

              // 节流tool events渲染
              if (!s._toolRenderPending) {
                s._toolRenderPending = true
                setTimeout(() => {
                  renderResults()
                  s._toolRenderPending = false
                }, 200)
              }

              if (event.result && event.result.includes('Navigated to ')) {
                const url = event.result.split('Navigated to ')[1].trim()
                const prevFrame = el('#preview-frame');
                const prevUrl = el('#preview-url');
                if (prevFrame) prevFrame.src = url
                if (prevUrl) prevUrl.value = url
              }
            } else if (data.type === 'status') {
              if (data.value === 'starting') { s.logs.push('已连接，开始执行...'); renderResults() }
              if (data.value === 'done') {
                s.logs.push('执行完成');
                s._pendingResponse = false
                scheduleSave()
                s._taskDone = true;
                finalizePlanningIfNeeded(s)
                s.response = buildTaskSummary(s)
                s._responseKind = 'summary'
                scheduleSave()
                sseEnded = true
                es.close();
                resetButton();
                if (idleTimer) {
                  clearInterval(idleTimer)
                  idleTimer = null
                }
                autoSaveResult(s)
                renderResults() // 重新渲染以显示完整 Markdown
              }
            } else if (data.type === 'error') {
              s._pendingResponse = false
              s.logs.push(`错误：${data.message}`); renderResults(); es.close()
              if (!s.response) {
                s.response = `发生错误：${data.message || '未知错误'}`
                s._responseKind = 'error'
                scheduleSave()
              }
              scheduleSave()
              sseEnded = true
              if (idleTimer) {
                clearInterval(idleTimer)
                idleTimer = null
              }
              resetButton();
            } else if (data.type === 'log') {
              s.logs.push(data.text)
              scheduleSave()
              renderResults()
            } else if (data.type === 'navigate') {
              const prevFrame = el('#preview-frame');
              const prevUrl = el('#preview-url');
              if (prevFrame) prevFrame.src = data.url
              if (prevUrl) prevUrl.value = data.url
            } else if (data.type === 'answer') {
              s._rawAnswer = data.text || ''
            } else if (data.type === 'answer_chunk') {
              s._rawAnswer += data.text || ''
            } else if (data.type === 'end') {
              s._pendingResponse = false
              scheduleSave()
              renderResults()
              sseEnded = true
              es.close()
              resetButton()
              if (idleTimer) {
                clearInterval(idleTimer)
                idleTimer = null
              }
            }
          } catch (_) { }
        }

        es.onerror = async () => {
          if (sseEnded || !s._pendingResponse) {
            return
          }
          es.close()
          const base = getApiBase()
          if (!s.logs.length || !s.logs[s.logs.length - 1].includes('用户中断')) {
            s.logs.push(`⚠️ 连接已断开。请检查后端地址${base ? `（当前：${base}）` : ''}，或重试。`)
          }
          s._pendingResponse = false
          if (!s.response) {
            s.response = `连接失败，请检查后端地址${base ? `（当前：${base}）` : ''}，或稍后重试。`
            s._responseKind = 'error'
            scheduleSave()
          }
          scheduleSave()
          renderResults()
          if (idleTimer) {
            clearInterval(idleTimer)
            idleTimer = null
          }
          resetButton();
        }
      }
      save()
    } catch (e) {
      console.error(e)
      resetButton();
    }
  }

  // Bind click
  const btnSend = el('#runStream')
  if (btnSend) btnSend.onclick = () => runTask('stream')

  // Bind keys
  el('#prompt').onkeydown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault() // Prevent newline
      // Check if button is in stop mode (running)
      if (btnSend && btnSend.classList.contains('stop')) {
        // Maybe do nothing or stop? User usually expects Enter to send.
        // If running, Enter probably shouldn't trigger new run or stop.
        return;
      }
      runTask('stream')
    }
  }

  // Optional elements - add null checks
  const previewGo = el('#preview-go')
  if (previewGo) {
    previewGo.onclick = () => {
      const url = el('#preview-url')?.value.trim()
      if (url) el('#preview-frame').src = url
    }
  }

  const fileLoad = el('#file-load')
  if (fileLoad) {
    fileLoad.onclick = async () => {
      const path = el('#file-path')?.value.trim()
      if (!path) return
      const res = await fetch(apiUrl(`/fs/view?path=${encodeURIComponent(path)}`))
      const data = await res.json()
      if (data.content !== undefined) el('#file-content').value = data.content
    }
  }

  const fileSave = el('#file-save')
  if (fileSave) {
    fileSave.onclick = async () => {
      const path = el('#file-path')?.value.trim()
      const content = el('#file-content')?.value
      if (!path) return
      await fetch(apiUrl('/fs/write'), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ path, content }) })
    }
  }

  const modeAgent = el('#mode-agent')
  if (modeAgent) {
    modeAgent.onchange = e => { state.useAgent = e.target.checked }
  }

  const modeButton = el('#agent-mode-btn')
  const modeDropdown = el('#agent-mode-dropdown')
  const modeText = el('#current-mode-text')

  const setAgentMode = (mode) => {
    console.log('Setting agent mode:', mode)
    const normalized = mode === 'planning' ? 'planning' : 'direct'
    state.agentMode = normalized
    if (modeText) modeText.textContent = normalized === 'planning' ? 'plan' : 'build'
    if (modeDropdown) modeDropdown.classList.add('hidden')
    console.log('Agent mode set to:', state.agentMode)
  }

  if (modeButton && modeDropdown) {
    modeButton.onclick = (e) => {
      e.stopPropagation()
      e.preventDefault()
      console.log('Mode button clicked')
      modeDropdown.classList.toggle('hidden')
      console.log('Dropdown hidden:', modeDropdown.classList.contains('hidden'))
    }
    document.addEventListener('click', () => {
      if (modeDropdown) modeDropdown.classList.add('hidden')
    })
  }

  // 使用事件委托来处理模式选项点击
  if (modeDropdown) {
    modeDropdown.addEventListener('click', (e) => {
      const opt = e.target.closest('.mode-option')
      if (opt) {
        e.stopPropagation()
        e.preventDefault()
        const mode = opt.getAttribute('data-mode')
        console.log('Mode option clicked:', mode)
        setAgentMode(mode)
      }
    })
  }

  if (modeText) {
    const initial = modeText.textContent.trim().toLowerCase()
    // ✅ 修复：'build' 对应 planning 模式（因为构建项目需要规划）
    if (initial === 'plan' || initial === 'planning' || initial === 'build') {
      state.agentMode = 'planning'
    } else {
      state.agentMode = 'direct'
    }
    console.log('Initial agent mode:', state.agentMode, '(from text:', initial + ')')
  }

  const modelSelect = el('#model')
  if (modelSelect) {
    modelSelect.onchange = e => { state.model = e.target.value.trim() }
  }

  const autoSave = el('#auto-save')
  if (autoSave) {
    autoSave.onchange = e => {
      state.autoSave = e.target.checked
      localStorage.setItem('manus_autosave', state.autoSave)
    }
    autoSave.checked = state.autoSave
  }

  // Set initial auto-save state (if element exists)
  const autoSaveInit = el('#auto-save')
  if (autoSaveInit) {
    autoSaveInit.checked = state.autoSave
  }
}

function init() {
  console.log('=== Manus 初始化开始 ===')
  load()
  if (state.sessions.length) { state.activeId = state.sessions[0].id }
  console.log('准备绑定 UI 事件...')
  bindUI()
  console.log('准备渲染界面...')
  renderAll()
  console.log('=== Manus 初始化完成 ===')
}

document.addEventListener('DOMContentLoaded', init)
