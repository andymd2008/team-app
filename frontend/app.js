const leagues = document.querySelector('#leagues');
const status = document.querySelector('#status');
const updated = document.querySelector('#updated span');
const refresh = document.querySelector('#refresh');
const leagueTemplate = document.querySelector('#league-template');
const cardTemplate = document.querySelector('#card-template');
const sections = new Map();
const percent = new Intl.NumberFormat(undefined, { style: 'percent', maximumFractionDigits: 1 });
const dateTime = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' });
const limit = 3;

async function getJson(path) {
  const response = await fetch(path, { cache: 'no-store' });
  if (!response.ok) throw new Error(`Request failed (${response.status})`);
  return response.json();
}

function readPicks(key) {
  try {
    const saved = JSON.parse(localStorage.getItem(key));
    if (Array.isArray(saved)) return new Set(saved.slice(0, limit));
  } catch {
    // The picker still works for the current page when storage is unavailable.
  }
  return new Set();
}

function renderCards(section) {
  const cards = [...section.picks].flatMap(id => {
    const team = section.teams.get(id);
    if (!team) return [];

    const card = cardTemplate.content.firstElementChild.cloneNode(true);
    const record = [team.wins, team.losses];
    if (section.league === 'nfl') record.push(team.ties);
    card.querySelector('h3').textContent = team.name;
    card.querySelector('.division').textContent = team.division;
    card.querySelector('.record').textContent = record.join('–');
    card.querySelector('.pct').textContent = percent.format(team.pct);
    card.querySelector('.rank').textContent = `#${team.division_rank}`;
    return [card];
  });

  section.cards.replaceChildren(...cards);
  const message = section.teams.size ? 'Pick up to three teams to see their standings.' : 'No teams are available.';
  section.message.textContent = section.error || (cards.length ? '' : message);
  const pickedCount = section.options.querySelectorAll('input:checked').length;
  for (const input of section.options.querySelectorAll('input')) {
    input.disabled = !input.checked && pickedCount >= limit;
  }
}

function createSection(league) {
  const element = leagueTemplate.content.firstElementChild.cloneNode(true);
  const heading = element.querySelector('h2');
  heading.textContent = league.toUpperCase();
  heading.id = `league-${league}`;
  element.setAttribute('aria-labelledby', heading.id);

  const key = `sports-standings:picks:${league}`;
  const section = {
    league,
    element,
    picker: element.querySelector('.picker'),
    options: element.querySelector('.options'),
    cards: element.querySelector('.cards'),
    message: element.querySelector('.league-status'),
    picks: readPicks(key),
    teams: new Map(),
    updated: null,
    error: '',
  };
  section.picker.hidden = true;
  section.message.textContent = 'Loading standings…';
  section.options.addEventListener('change', event => {
    const input = event.target;
    section.picks = new Set([...section.picks].filter(id => section.teams.has(id)));
    if (input.checked) section.picks.add(input.value);
    else section.picks.delete(input.value);

    try {
      localStorage.setItem(key, JSON.stringify([...section.picks]));
    } catch {
      status.textContent = 'Browser storage is unavailable. Picks will last for this page only.';
    }
    renderCards(section);
  });
  return section;
}

async function loadStandings(section) {
  try {
    const data = await getJson(`/api/standings/${encodeURIComponent(section.league)}`);
    section.teams = new Map(data.teams.map(team => [team.id, team]));
    section.updated = Date.parse(data.updated);
    section.error = '';
    section.picker.hidden = !section.teams.size;

    const sortedTeams = [...section.teams.values()].sort((a, b) => a.name.localeCompare(b.name));
    const options = sortedTeams.map(team => {
      const label = document.createElement('label');
      const input = document.createElement('input');
      input.type = 'checkbox';
      input.value = team.id;
      input.checked = section.picks.has(team.id);
      label.append(input, team.name);
      return label;
    });
    section.options.replaceChildren(...options);
  } catch {
    section.error = section.teams.size
      ? 'Refresh failed. Showing the last loaded standings.'
      : 'Standings are unavailable. Use Refresh to try again.';
  }
  renderCards(section);
}

async function loadDashboard() {
  refresh.disabled = true;
  status.textContent = 'Loading standings…';

  try {
    const available = await getJson('/api/leagues');
    for (const league of sections.keys()) {
      if (!available.includes(league)) {
        sections.get(league).element.remove();
        sections.delete(league);
      }
    }
    const active = available.map(league => {
      if (!sections.has(league)) sections.set(league, createSection(league));
      const section = sections.get(league);
      if (!section.element.isConnected) leagues.append(section.element);
      return section;
    });
    await Promise.all(active.map(loadStandings));
    const dates = active.map(section => section.updated).filter(Number.isFinite);
    updated.textContent = dates.length ? dateTime.format(Math.max(...dates)) : '—';
    status.textContent = active.length ? '' : 'No leagues are available.';
  } catch {
    status.textContent = 'Could not load leagues. Use Refresh to try again.';
  } finally {
    refresh.disabled = false;
  }
}

refresh.addEventListener('click', loadDashboard);
loadDashboard();
