const messages = document.querySelector('#messages');
const form = document.querySelector('#chat');
const input = document.querySelector('#message');
const action = document.querySelector('#action');
const newSession = document.querySelector('#new');

let sessionId;
let controller;
let working = false;
let stopping = false;

function add(text, kind = 'status') {
  const element = document.createElement('div');
  element.className = kind === 'user' ? 'message user'
    : kind === 'error' ? 'status error'
      : kind === 'assistant' ? 'message assistant' : 'status';
  element.textContent = text;
  messages.append(element);
  messages.scrollTop = messages.scrollHeight;
}

function formatPlan(plan) {
  if (!plan?.notebooks?.length) return '';
  return plan.notebooks.map((notebook, index) => {
    const topics = notebook.subtopics.map(topic => `    • ${topic}`).join('\n');
    return `${index + 1}. ${notebook.title}\n   Difficulty: ${notebook.difficulty}\n   Subtopics:\n${topics}`;
  }).join('\n\n');
}

function formatClarification(data) {
  if (data.options?.length) {
    const options = data.options.map((option, index) => {
      const label = String.fromCharCode(65 + index);
      return `  • ${label}. ${option}`;
    }).join('\n');
    return `${data.question}\n\n${options}`;
  }

  // Keep responses readable if an older model packs A), B), etc. into the question.
  const split = data.question.split(/\s+(?=[A-Z]\)\s)/);
  if (split.length > 1) {
    return `${split[0]}\n\n${split.slice(1).map(option => `  • ${option}`).join('\n')}`;
  }
  return data.question;
}

function setWorking(value) {
  working = value;
  input.disabled = value;
  newSession.disabled = value;
  action.type = value ? 'button' : 'submit';
  action.textContent = value ? 'Stop' : 'Send';
  action.classList.toggle('stop', value);
  if (!value) input.focus();
}

async function createSession(clearMessages = true) {
  const response = await fetch('/sessions', { method: 'POST' });
  if (!response.ok) throw new Error('Could not create a session.');
  sessionId = (await response.json()).session_id;
  if (clearMessages) {
    messages.replaceChildren();
    add('New session ready. What do you want to learn?', 'assistant');
  }
}

async function fresh() {
  if (sessionId) await fetch(`/sessions/${sessionId}`, { method: 'DELETE' });
  await createSession();
}

async function stop() {
  if (!working) return;
  stopping = true;
  controller?.abort();
  const stoppedSession = sessionId;
  add('Generation stopped. The previous session memory was cleared.', 'assistant');
  if (stoppedSession) await fetch(`/sessions/${stoppedSession}`, { method: 'DELETE' });
  await createSession(false);
  stopping = false;
  setWorking(false);
}

async function send(message) {
  add(message, 'user');
  setWorking(true);
  controller = new AbortController();
  try {
    const response = await fetch('/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ session_id: sessionId, message }),
      signal: controller.signal,
    });
    if (!response.ok) {
      add((await response.json()).detail, 'error');
      return;
    }
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const blocks = buffer.split('\n\n');
      buffer = blocks.pop();
      for (const block of blocks) {
        const event = block.match(/^event: (.+)$/m)?.[1];
        const raw = block.match(/^data: (.+)$/m)?.[1];
        if (!raw) continue;
        const data = JSON.parse(raw);
        if (event === 'interrupt') {
          if (data.type === 'clarification') {
            add(formatClarification(data), 'assistant');
          } else {
            const plan = data.plan ? `\n\nProposed curriculum:\n\n${formatPlan(data.plan)}` : '';
            add(`${data.question}${plan}`, 'assistant');
          }
        } else if (event === 'error') {
          add(data.message, 'error');
        } else if (event === 'status' && data.node !== 'workflow') {
          if (data.assistant_response) {
            add(data.assistant_response, 'assistant');
          } else {
            add(data.subtopic ? `✓ ${data.node}: ${data.subtopic}` : `✓ ${data.node}`);
          }
        } else if (event === 'complete') {
          if (!document.querySelector('.message.assistant:last-child')) {
            add('Notebook generation completed.', 'assistant');
          }
        }
      }
    }
  } catch (error) {
    if (error.name !== 'AbortError') add(error.message, 'error');
  } finally {
    controller = undefined;
    if (!stopping) setWorking(false);
  }
}

form.addEventListener('submit', event => {
  event.preventDefault();
  if (working) return;
  const value = input.value.trim();
  if (value) {
    input.value = '';
    send(value);
  }
});

input.addEventListener('keydown', event => {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault();
    form.requestSubmit();
  }
});

action.addEventListener('click', event => {
  if (working) {
    event.preventDefault();
    stop();
  }
});

newSession.addEventListener('click', fresh);
fresh().catch(error => add(error.message, 'error'));
