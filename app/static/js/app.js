// TED Tender Monitor - Frontend JavaScript

let authToken = localStorage.getItem('token');
let currentUser = null;
let subscriptionsCache = [];
let openDeliveryFormId = null;
let timezoneOptionsCache = null;
let timezoneLabelCache = null;
let adminUsersCache = [];
let selectedAdminUserId = null;
const SUPPORT_EMAIL = 'office@eutends.com';

function getUiLanguage() {
    if (typeof currentLanguage !== 'undefined' && currentLanguage) {
        return currentLanguage;
    }
    return localStorage.getItem('language') || 'en';
}

function mapApiError(detail) {
    const text = String(detail || '').trim();
    if (!text) return t('common.error');
    if (text.includes(SUPPORT_EMAIL)) return text;
    if (text === 'Inactive user') return `${t('common.error')}: ${SUPPORT_EMAIL}`;
    return text;
}

const fallbackTimezones = [
    'UTC',
    'Europe/London',
    'Europe/Berlin',
    'Europe/Paris',
    'Europe/Madrid',
    'Europe/Rome',
    'Europe/Warsaw',
    'Europe/Kiev',
    'Europe/Moscow',
    'Asia/Tbilisi',
    'Asia/Baku',
    'Asia/Dubai',
    'Asia/Almaty',
    'Asia/Tashkent',
    'Asia/Kolkata',
    'Asia/Bangkok',
    'Asia/Singapore',
    'Asia/Tokyo',
    'Australia/Sydney',
    'America/New_York',
    'America/Chicago',
    'America/Denver',
    'America/Los_Angeles',
    'America/Toronto',
    'America/Sao_Paulo'
];

function getBrowserTimezone() {
    return Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC';
}

function getTimezoneOptions() {
    if (timezoneOptionsCache) {
        return timezoneOptionsCache;
    }
    let tzList = [];
    if (typeof Intl.supportedValuesOf === 'function') {
        try {
            tzList = Intl.supportedValuesOf('timeZone') || [];
        } catch (e) {
            tzList = [];
        }
    }
    const merged = [...fallbackTimezones, ...tzList];
    timezoneOptionsCache = Array.from(new Set(merged)).sort((a, b) => a.localeCompare(b));
    return timezoneOptionsCache;
}

function getTimezoneLabel(timezone) {
    if (!timezoneLabelCache) {
        timezoneLabelCache = {};
    }
    if (timezoneLabelCache[timezone]) {
        return timezoneLabelCache[timezone];
    }
    try {
        const now = new Date();
        const timeText = new Intl.DateTimeFormat('en-GB', {
            timeZone: timezone,
            hour: '2-digit',
            minute: '2-digit',
            hour12: false
        }).format(now);
        let offsetText = 'UTC';
        try {
            const parts = new Intl.DateTimeFormat('en-US', {
                timeZone: timezone,
                timeZoneName: 'shortOffset'
            }).formatToParts(now);
            const raw = parts.find(p => p.type === 'timeZoneName')?.value || '';
            if (raw) {
                offsetText = raw.replace('GMT', 'UTC');
                const match = offsetText.match(/^UTC([+-])(\d{1,2})(?::?(\d{2}))?$/);
                if (match) {
                    const sign = match[1];
                    const hh = String(match[2]).padStart(2, '0');
                    const mm = String(match[3] || '00').padStart(2, '0');
                    offsetText = `UTC${sign}${hh}:${mm}`;
                }
            }
        } catch (e) {
            offsetText = timezone === 'UTC' ? 'UTC+00:00' : 'UTC';
        }
        const label = `${timezone} (${offsetText}, ${timeText})`;
        timezoneLabelCache[timezone] = label;
        return label;
    } catch (e) {
        return timezone;
    }
}

function buildTimezoneSelectOptions(selectedTimezone) {
    const browserTimezone = getBrowserTimezone();
    const selected = selectedTimezone || browserTimezone;
    const all = getTimezoneOptions();
    const values = all.includes(selected) ? all : [selected, ...all];
    const manualValues = values.filter(tz => tz !== browserTimezone);
    const browserLabel = getTimezoneLabel(browserTimezone);
    const autoOption = `<option value="${browserTimezone}" ${selected === browserTimezone ? 'selected' : ''}>Auto (${browserLabel})</option>`;
    const manualOptions = manualValues.map(tz => `<option value="${tz}" ${tz === selected ? 'selected' : ''}>${getTimezoneLabel(tz)}</option>`).join('');
    return `${autoOption}${manualOptions}`;
}

// Search pagination
let currentSearchParams = null;
let currentPage = 1;
let allSearchResults = [];

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    if (authToken) {
        verifyToken();
    } else {
        // Explicitly set guest UI
        const auth = document.getElementById('auth-section');
        const app = document.getElementById('app-section');
        if (auth) auth.style.display = 'block';
        if (app) app.style.display = 'none';
        const navMenu = document.getElementById('main-nav');
        if (navMenu) navMenu.style.display = 'none';
        const topLogout = document.getElementById('top-logout-btn');
        if (topLogout) topLogout.style.display = 'none';
    }

    // Toggle telegram chat ID field
    document.getElementById('sub-notify-telegram')?.addEventListener('change', (e) => {
        document.getElementById('telegram-chat-group').style.display = e.target.checked ? 'block' : 'none';
    });

    // Nav handlers (hash-based, intercept only on root page)
    document.querySelectorAll('a.nav-link').forEach(a => {
        a.addEventListener('click', (ev) => {
            const href = a.getAttribute('href') || '';
            const onRoot = location.pathname === '/';
            const isHashNav = href === '/' || href.startsWith('/#');
            // If not authenticated, block protected links
            const requiresAuth = href.includes('subscriptions');
            if (!authToken && requiresAuth) {
                ev.preventDefault();
                const auth = document.getElementById('auth-section');
                const app = document.getElementById('app-section');
                if (auth) auth.style.display = 'block';
                if (app) app.style.display = 'none';
                return;
            }
            if (onRoot && isHashNav) {
                ev.preventDefault();
                if (href.includes('#subscriptions')) {
                    showSection('subscriptions');
                    setActiveMainNav('subscriptions');
                    history.replaceState(null, '', '/#subscriptions');
                } else {
                    showSection('search');
                    setActiveMainNav('search');
                    history.replaceState(null, '', '/');
                }
            }
            // If not on root, allow normal navigation to switch page
        });
    });
});

// Auth Functions
function showTab(tab, event) {
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));

    // If called from event, use event.target; otherwise find the button manually
    if (event && event.target) {
        event.target.classList.add('active');
    } else {
        // Find and activate the correct tab button
        const tabButtons = document.querySelectorAll('.tab-btn');
        tabButtons.forEach(btn => {
            if ((tab === 'login' && btn.textContent.includes('Вход')) ||
                (tab === 'register' && btn.textContent.includes('Регистрация'))) {
                btn.classList.add('active');
            }
        });
    }

    document.getElementById('login-form').style.display = tab === 'login' ? 'block' : 'none';
    document.getElementById('register-form').style.display = tab === 'register' ? 'block' : 'none';
}

async function register() {
    const email = document.getElementById('register-email').value;
    const username = document.getElementById('register-username').value;
    const password = document.getElementById('register-password').value;

    try {
        const response = await fetch('/api/auth/register', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-Language': getUiLanguage()
            },
            body: JSON.stringify({email, username, password, preferred_language: getUiLanguage()})
        });

        if (response.ok) {
            // Clear registration form
            document.getElementById('register-email').value = '';
            document.getElementById('register-username').value = '';
            document.getElementById('register-password').value = '';
            document.getElementById('register-error').textContent = '';

            // Pre-fill login form with username
            document.getElementById('login-username').value = username;

            // Switch to login tab
            showTab('login');

            // Show success message in login form
            const loginForm = document.getElementById('login-form');
            const successMsg = document.createElement('div');
            successMsg.style.cssText = 'background: #d4edda; color: #155724; padding: 10px; border-radius: 5px; margin-bottom: 15px; border: 1px solid #c3e6cb;';
            successMsg.innerHTML = t('auth.success.registration');
            loginForm.insertBefore(successMsg, loginForm.firstChild);

            // Remove success message after 5 seconds
            setTimeout(() => successMsg.remove(), 5000);
        } else {
            const error = await response.json();
            document.getElementById('register-error').textContent = mapApiError(error.detail);
        }
    } catch (error) {
        document.getElementById('register-error').textContent = t('common.error');
    }
}

async function login() {
    const username = document.getElementById('login-username').value;
    const password = document.getElementById('login-password').value;

    try {
        const formData = new FormData();
        formData.append('username', username);
        formData.append('password', password);

        const response = await fetch('/api/auth/login', {
            method: 'POST',
            headers: {'X-Language': getUiLanguage()},
            body: formData
        });

        if (response.ok) {
            const data = await response.json();
            authToken = data.access_token;
            localStorage.setItem('token', authToken);
            await loadApp();
        } else {
            const error = await response.json();
            document.getElementById('login-error').textContent = mapApiError(error.detail);
        }
    } catch (error) {
        document.getElementById('login-error').textContent = t('common.error');
    }
}

async function verifyToken() {
    try {
        const response = await fetch('/api/auth/me', {
            headers: {'Authorization': `Bearer ${authToken}`}
        });

        if (response.ok) {
            await loadApp();
        } else {
            logout();
        }
    } catch (error) {
        logout();
    }
}

async function loadApp() {
    try {
        const response = await fetch('/api/auth/me', {
            headers: {'Authorization': `Bearer ${authToken}`}
        });

        if (response.ok) {
            currentUser = await response.json();
            document.getElementById('user-email').textContent = currentUser.email;

            // Show navigation menu
            const navMenu = document.getElementById('main-nav');
            if (navMenu) {
                navMenu.style.display = 'flex';

                // Show admin link if user is admin
                if (currentUser.is_admin) {
                    const adminNavLink = document.getElementById('admin-nav-link');
                    if (adminNavLink) adminNavLink.style.display = 'block';
                }
            }
            // Show top right actions
            document.getElementById('top-logout-btn') && (document.getElementById('top-logout-btn').style.display = 'inline-block');

            // Show admin badge if user is admin
            if (currentUser.is_admin) {
                document.getElementById('user-email').innerHTML = `${currentUser.email} <span style="background: #e74c3c; color: white; padding: 2px 8px; border-radius: 3px; font-size: 0.8em; margin-left: 5px;">ADMIN</span>`;
            }

            // Show/hide sections based on user role
            const adminSection = document.getElementById('admin-section');
            const searchSection = document.getElementById('search-section');
            const subscriptionsSection = document.getElementById('subscriptions-section');
            const settingsSection = document.getElementById('settings-section');

            if (currentUser.is_admin) {
                // Admin: show admin panel, hide search
                if (adminSection) adminSection.style.display = 'block';
                if (searchSection) searchSection.style.display = 'none';

                await loadAdminStats();
                await loadEmailSettings();
                fillAdminTestTargets();
                await loadUsers();
                if (!adminSection && window.location.pathname !== '/admin') {
                    window.location.href = '/admin';
                    return;
                }
            } else {
                // Regular user: hide admin panel, show search
                if (adminSection) adminSection.style.display = 'none';
                if (searchSection) searchSection.style.display = 'block';

                // Load subscriptions only if on subscriptions page
                if (subscriptionsSection) {
                    await loadSubscriptions();
                }
                // Load settings defaults if section exists
                if (settingsSection) {
                    document.getElementById('pref-tz-hint') && (document.getElementById('pref-tz-hint').textContent = Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC');
                }
            }

            document.getElementById('auth-section').style.display = 'none';
            document.getElementById('app-section').style.display = 'block';

            if (currentUser.is_admin) {
                showSection('admin');
                setActiveMainNav('admin');
            } else {
                if (location.hash === '#subscriptions') {
                    showSection('subscriptions');
                    setActiveMainNav('subscriptions');
                } else {
                    showSection('search');
                    setActiveMainNav('search');
                }
            }
        } else {
            logout();
            return;
        }
    } catch (error) {
        console.error('Failed to load app:', error);
        logout();
    }
}

function logout() {
    authToken = null;
    currentUser = null;
    localStorage.removeItem('token');

    // Hide navigation menu
    const navMenu = document.getElementById('main-nav');
    if (navMenu) {
        navMenu.style.display = 'none';
    }
    // Hide top right actions
    document.getElementById('top-logout-btn') && (document.getElementById('top-logout-btn').style.display = 'none');

    // Reset admin nav link visibility
    const adminNavLink = document.getElementById('admin-nav-link');
    if (adminNavLink) {
        adminNavLink.style.display = 'none';
    }

    document.getElementById('auth-section').style.display = 'block';
    document.getElementById('app-section').style.display = 'none';

    // Redirect to home page if on other pages
    if (window.location.pathname !== '/') {
        window.location.href = '/';
    }
}

// Subscription Functions
function showAddSubscription() {
    document.getElementById('add-subscription-section').style.display = 'block';
}

function hideAddSubscription() {
    document.getElementById('add-subscription-section').style.display = 'none';
    document.getElementById('subscription-form').reset();
}

async function loadSubscriptions() {
    try {
        const response = await fetch('/api/subscriptions/', {
            headers: {'Authorization': `Bearer ${authToken}`}
        });

        if (response.ok) {
            const subscriptions = await response.json();
            subscriptionsCache = Array.isArray(subscriptions) ? subscriptions : [];
            renderSubscriptions(subscriptions);
        } else if (response.status === 401) {
            logout();
        }
    } catch (error) {
        console.error('Failed to load subscriptions:', error);
    }
}

function renderSubscriptions(subscriptions) {
    const container = document.getElementById('subscriptions-list');
    if (!container) {
        // No subscriptions container on this page
        return;
    }

    if (subscriptions.length === 0) {
        container.innerHTML = `<p>${t('msg.no.subscriptions')}</p>`;
        return;
    }

    const browserTimezone = getBrowserTimezone();
    const escapeAttr = (value) => String(value ?? '').replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    container.innerHTML = subscriptions.map(sub => `
        <div class="subscription-card">
            <h3>
                ${sub.name}
                <span class="status-badge ${sub.is_active ? 'status-active' : 'status-inactive'}">
                    ${sub.is_active ? t('subscriptions.active') : t('subscriptions.inactive')}
                </span>
            </h3>
            <div class="filters">
                ${sub.countries.length > 0 ? `
                    <div class="filter-item">
                        <span class="filter-label">${t('sub.card.countries')}</span>
                        <span class="filter-value">${sub.countries.join(', ')}</span>
                    </div>
                ` : ''}
                ${sub.cpv_codes.length > 0 ? `
                    <div class="filter-item">
                        <span class="filter-label">${t('sub.card.cpv')}</span>
                        <span class="filter-value">${sub.cpv_codes.join(', ')}</span>
                    </div>
                ` : ''}
                ${sub.keywords.length > 0 ? `
                    <div class="filter-item">
                        <span class="filter-label">${t('sub.card.keywords')}</span>
                        <span class="filter-value">${sub.keywords.join(', ')}</span>
                    </div>
                ` : ''}
                ${sub.exclude_keywords && sub.exclude_keywords.length > 0 ? `
                    <div class="filter-item">
                        <span class="filter-label">${t('sub.card.exclude')}</span>
                        <span class="filter-value">${sub.exclude_keywords.join(', ')}</span>
                    </div>
                ` : ''}
                ${sub.date_from || sub.date_to ? `
                    <div class="filter-item">
                        <span class="filter-label">${t('sub.card.dates')}</span>
                        <span class="filter-value">
                            ${sub.date_from || t('sub.card.any')} - ${sub.date_to || t('sub.card.any')}
                        </span>
                    </div>
                ` : ''}
                ${sub.min_value || sub.max_value ? `
                    <div class="filter-item">
                        <span class="filter-label">${t('sub.card.value')}</span>
                        <span class="filter-value">
                            ${sub.min_value ? `€${sub.min_value.toLocaleString()}` : '€0'} -
                            ${sub.max_value ? `€${sub.max_value.toLocaleString()}` : '∞'}
                        </span>
                    </div>
                ` : ''}
                <div class="filter-item">
                    <span class="filter-label">${t('subscriptions.notifications')}</span>
                    <span class="filter-value">
                        ${sub.notify_email ? t('subscriptions.email') : ''}
                        ${sub.notify_telegram ? t('subscriptions.telegram') : ''}
                    </span>
                </div>
                <div class="filter-item">
                    <span class="filter-label">${t('subscriptions.delivery.label')}</span>
                    <span class="filter-value">${sub.delivery_time || '12:00'} (${sub.delivery_timezone || 'UTC'})</span>
                </div>
            </div>
            <div class="subscription-actions">
                <button class="btn-secondary" onclick="sendSubscriptionNow(${sub.id})">
                    ${t('subscriptions.send_now')}
                </button>
                <button class="btn-secondary" onclick="toggleDeliveryForm(${sub.id})">
                    ${t('subscriptions.delivery')}
                </button>
                <button class="btn-toggle" onclick="toggleSubscription(${sub.id}, ${!sub.is_active})">
                    ${sub.is_active ? t('sub.pause') : t('sub.activate')}
                </button>
                <button class="btn-delete" onclick="deleteSubscription(${sub.id})">${t('common.delete')}</button>
            </div>
            <div id="delivery-form-${sub.id}" style="display: ${openDeliveryFormId === sub.id ? 'block' : 'none'}; margin-top: 12px; background: #f8f9fa; border: 1px solid #dee2e6; border-radius: 8px; padding: 12px;">
                <div class="form-row">
                    <div class="form-group">
                        <label>${t('subscriptions.delivery.recipient')}</label>
                        <input type="email" id="delivery-email-${sub.id}" value="${escapeAttr(sub.notification_email || '')}" placeholder="user@example.com">
                    </div>
                    <div class="form-group">
                        <label>${t('subscriptions.telegram')}</label>
                        <input type="text" id="delivery-telegram-${sub.id}" value="${escapeAttr(sub.telegram_username || sub.telegram_chat_id || '')}" placeholder="@username or chat_id">
                    </div>
                </div>
                <div class="form-row">
                    <div class="form-group">
                        <label>${t('subscriptions.delivery.time')}</label>
                        <input type="text" id="delivery-time-${sub.id}" value="${escapeAttr(sub.delivery_time || '12:00')}" placeholder="12:00">
                    </div>
                    <div class="form-group">
                        <label>${t('subscriptions.delivery.tz')}</label>
                        <select id="delivery-tz-${sub.id}">${buildTimezoneSelectOptions(sub.delivery_timezone || browserTimezone)}</select>
                    </div>
                </div>
                <div style="display:flex; gap:10px;">
                    <button class="btn-primary" onclick="saveDeliverySettings(${sub.id})">${t('common.save')}</button>
                    <button class="btn-secondary" onclick="toggleDeliveryForm(${sub.id})">${t('common.cancel')}</button>
                </div>
            </div>
        </div>
    `).join('');
}

async function createSubscription(event) {
    event.preventDefault();
    const browserTimezone = getBrowserTimezone();

    const data = {
        name: document.getElementById('sub-name').value,
        countries: parseCommaList(document.getElementById('sub-countries').value),
        cpv_codes: parseCommaList(document.getElementById('sub-cpv').value),
        keywords: parseCommaList(document.getElementById('sub-keywords').value),
        exclude_keywords: parseCommaList(document.getElementById('sub-exclude').value),
        min_value: parseInt(document.getElementById('sub-min-value').value) || null,
        max_value: parseInt(document.getElementById('sub-max-value').value) || null,
        notify_email: document.getElementById('sub-notify-email').checked,
        notify_telegram: document.getElementById('sub-notify-telegram').checked,
        telegram_chat_id: document.getElementById('sub-telegram-chat').value || null,
        delivery_time: '12:00',
        delivery_timezone: browserTimezone
    };

    try {
        const response = await fetch('/api/subscriptions/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${authToken}`
            },
            body: JSON.stringify(data)
        });

        if (response.ok) {
            alert(t('msg.subscription.created'));
            hideAddSubscription();
            await loadSubscriptions();
        } else {
            const error = await response.json();
            alert(`${t('common.error')}: ${error.detail}`);
        }
    } catch (error) {
        alert(t('common.error'));
    }
}

async function toggleSubscription(id, isActive) {
    try {
        const response = await fetch(`/api/subscriptions/${id}`, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${authToken}`
            },
            body: JSON.stringify({is_active: isActive})
        });

        if (response.ok) {
            await loadSubscriptions();
        }
    } catch (error) {
        alert(t('common.error'));
    }
}

async function deleteSubscription(id) {
    if (!confirm(t('msg.confirm.delete'))) {
        return;
    }

    try {
        const response = await fetch(`/api/subscriptions/${id}`, {
            method: 'DELETE',
            headers: {'Authorization': `Bearer ${authToken}`}
        });

        if (response.ok || response.status === 204) {
            await loadSubscriptions();
        }
    } catch (error) {
        alert(t('common.error'));
    }
}

async function sendSubscriptionNow(id) {
    try {
        const response = await fetch(`/api/subscriptions/${id}/send-now`, {
            method: 'POST',
            headers: {'Authorization': `Bearer ${authToken}`}
        });
        const result = await response.json().catch(() => ({}));
        if (response.ok) {
            const emailLine = result.email ? `${result.email.target} (${result.email.sent ? 'ok' : 'failed'})` : '-';
            const tgLine = result.telegram ? `${result.telegram.target} (${result.telegram.sent ? 'ok' : 'failed'})` : '-';
            alert(`Отправлено: ${result.subscription_name}\nТендеров: ${result.tenders_count}\nEmail: ${emailLine}\nTelegram: ${tgLine}`);
        } else {
            alert(`${t('common.error')}: ${result.detail || response.status}`);
        }
    } catch (error) {
        alert(t('common.error'));
    }
}

function toggleDeliveryForm(id) {
    openDeliveryFormId = openDeliveryFormId === id ? null : id;
    renderSubscriptions(subscriptionsCache);
}

async function saveDeliverySettings(id) {
    try {
        const browserTimezone = getBrowserTimezone();
        const email = document.getElementById(`delivery-email-${id}`)?.value?.trim() || '';
        const tg = document.getElementById(`delivery-telegram-${id}`)?.value?.trim() || '';
        const time = document.getElementById(`delivery-time-${id}`)?.value?.trim() || '';
        const tz = document.getElementById(`delivery-tz-${id}`)?.value?.trim() || browserTimezone;
        if (time && !/^\d{2}:\d{2}$/.test(time)) {
            alert('Time must be HH:MM');
            return;
        }
        const payload = {
            notification_email: email || null,
            telegram_username: tg || null,
            delivery_time: time || null,
            delivery_timezone: tz || browserTimezone
        };
        const resp = await fetch(`/api/subscriptions/${id}`, {
            method: 'PUT',
            headers: {'Content-Type':'application/json','Authorization': `Bearer ${authToken}`},
            body: JSON.stringify(payload)
        });
        if (resp.ok) {
            openDeliveryFormId = null;
            await loadSubscriptions();
        } else {
            const err = await resp.json();
            alert(`Error: ${err.detail || resp.status}`);
        }
    } catch (e) {
        alert(t('common.error'));
    }
}

function parseCommaList(str) {
    return str ? str.split(',').map(s => s.trim()).filter(s => s) : [];
}

// Filter Toggle Functions
function toggleFilter(filterId) {
    const content = document.getElementById(filterId);
    const header = content.previousElementSibling;

    if (content.style.display === 'none' || content.style.display === '') {
        content.style.display = 'block';
        header.classList.add('active');
    } else {
        content.style.display = 'none';
        header.classList.remove('active');
    }
}

function clearFilters() {
    // Clear all checkboxes
    document.querySelectorAll('input[type="checkbox"]').forEach(cb => cb.checked = false);

    // Clear all radio buttons
    document.querySelectorAll('input[type="radio"]').forEach(rb => rb.checked = false);

    // Clear text inputs
    document.getElementById('search-keywords').value = '';
    document.getElementById('search-exclude-keywords').value = '';
    document.getElementById('search-min-value').value = '';
    document.getElementById('search-max-value').value = '';

    // Clear date inputs
    document.getElementById('search-date-from').value = '';
    document.getElementById('search-date-to').value = '';
    document.getElementById('search-deadline-from').value = '';
    document.getElementById('search-deadline-to').value = '';

    // Clear results
    document.getElementById('search-results').innerHTML = '';
}

function getCheckedValues(name) {
    return Array.from(document.querySelectorAll(`input[name="${name}"]:checked`))
        .map(cb => cb.value);
}

// Search Functions
// Translation function using MyMemory Translation API (free, no API key needed)
async function translateText(text, targetLang = 'ru') {
    if (!text || text.trim() === '') return text;

    try {
        const response = await fetch(`https://api.mymemory.translated.net/get?q=${encodeURIComponent(text)}&langpair=en|${targetLang}`);
        const data = await response.json();

        if (data.responseStatus === 200 && data.responseData && data.responseData.translatedText) {
            return data.responseData.translatedText;
        }
        return text; // Return original if translation fails
    } catch (error) {
        console.error('Translation error:', error);
        return text; // Return original on error
    }
}

// Translate multiple texts in parallel
async function translateMultiple(texts, targetLang = 'ru') {
    const translations = await Promise.all(
        texts.map(text => translateText(text, targetLang))
    );
    return translations;
}

async function searchTenders(event) {
    event.preventDefault();

    // Reset pagination
    currentPage = 1;
    allSearchResults = [];

    const resultsContainer = document.getElementById('search-results');
    resultsContainer.innerHTML = `<p>${t('search.loading')}</p>`;

    // Get countries from checkboxes
    const countries = getCheckedValues('country');

    // Get CPV codes from checkboxes
    const cpv_codes = getCheckedValues('cpv');

    // Get keywords from text input
    const keywords = parseCommaList(document.getElementById('search-keywords').value);
    const exclude_keywords = parseCommaList(document.getElementById('search-exclude-keywords').value);

    // Get value ranges
    let min_value = parseInt(document.getElementById('search-min-value').value) || null;
    let max_value = parseInt(document.getElementById('search-max-value').value) || null;

    // Check if any value range checkbox is selected
    const valueRanges = getCheckedValues('value-range');
    if (valueRanges.length > 0) {
        // Aggregate selected ranges into a combined min/max
        let mins = [], maxs = [];
        for (const r of valueRanges) {
            const [l, u] = r.split('-').map(x => parseInt(x));
            mins.push(l);
            maxs.push(u);
        }
        const aggMin = Math.min(...mins);
        const aggMax = Math.max(...maxs);
        if (!min_value || min_value < aggMin) min_value = aggMin;
        if (!max_value || max_value > aggMax) max_value = aggMax;
    }

    // Get date range
    let date_from = document.getElementById('search-date-from').value || null;
    let date_to = document.getElementById('search-date-to').value || null;

    // Check if any date range radio button is selected
    const dateRanges = getCheckedValues('date-range');
    if (dateRanges.length > 0 && dateRanges[0] !== '' && !date_from) {
        const today = new Date();
        const range = dateRanges[0];

        if (range === 'today') {
            date_from = today.toISOString().split('T')[0];
            date_to = today.toISOString().split('T')[0];
        } else if (range === 'week') {
            const weekAgo = new Date(today);
            weekAgo.setDate(today.getDate() - 7);
            date_from = weekAgo.toISOString().split('T')[0];
            date_to = today.toISOString().split('T')[0];  // До сегодняшнего дня
        } else if (range === 'month') {
            const monthAgo = new Date(today);
            monthAgo.setDate(today.getDate() - 30);
            date_from = monthAgo.toISOString().split('T')[0];
            date_to = today.toISOString().split('T')[0];  // До сегодняшнего дня
        } else if (range === 'quarter') {
            const quarterAgo = new Date(today);
            quarterAgo.setDate(today.getDate() - 90);
            date_from = quarterAgo.toISOString().split('T')[0];
            date_to = today.toISOString().split('T')[0];  // До сегодняшнего дня
        }
    }
    // Default to last 30 days if no dates provided
    if (!date_from && !date_to) {
        const today = new Date();
        const monthAgo = new Date(today);
        monthAgo.setDate(today.getDate() - 30);
        date_from = monthAgo.toISOString().split('T')[0];
        date_to = today.toISOString().split('T')[0];
    }

    // Get deadline range
    let deadline_from = document.getElementById('search-deadline-from').value || null;
    let deadline_to = document.getElementById('search-deadline-to').value || null;

    // Check if any deadline range radio button is selected
    const deadlineRanges = getCheckedValues('deadline-range');
    if (deadlineRanges.length > 0 && deadlineRanges[0] !== '' && !deadline_from) {
        const today = new Date();
        const range = deadlineRanges[0];

        if (range === 'week') {
            deadline_from = today.toISOString().split('T')[0];
            const weekLater = new Date(today);
            weekLater.setDate(today.getDate() + 7);
            deadline_to = weekLater.toISOString().split('T')[0];
        } else if (range === 'month') {
            deadline_from = today.toISOString().split('T')[0];
            const monthLater = new Date(today);
            monthLater.setDate(today.getDate() + 30);
            deadline_to = monthLater.toISOString().split('T')[0];
        } else if (range === 'quarter') {
            deadline_from = today.toISOString().split('T')[0];
            const quarterLater = new Date(today);
            quarterLater.setDate(today.getDate() + 90);
            deadline_to = quarterLater.toISOString().split('T')[0];
        }
    }

    // Get procurement level
    let procurement_level = null;
    const levelRadios = Array.from(document.querySelectorAll('input[name="procurement-level"]'));
    const levelSelected = levelRadios.find(rb => rb.checked && rb.value !== '');
    if (levelSelected) {
        procurement_level = levelSelected.value;
    }

    // Get participation format
    const participation_format = getCheckedValues('participation-format');

    // Get documentation languages
    const doc_languages = getCheckedValues('doc-lang');

    // Get nature of contract
    const nature_of_contract = getCheckedValues('nature');

    const data = {
        countries: countries,
        cpv_codes: cpv_codes,
        keywords: keywords,
        exclude_keywords: exclude_keywords,
        min_value: min_value,
        max_value: max_value,
        date_from: date_from,
        date_to: date_to,
        deadline_from: deadline_from,
        deadline_to: deadline_to,
        procurement_level: procurement_level,
        participation_format: participation_format,
        doc_languages: doc_languages,
        nature_of_contract: nature_of_contract,
        page: 1,
        limit: 100
    };

    // Save current search params for pagination
    currentSearchParams = data;

    try {
        const response = await fetch('/api/search/tenders', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${authToken}`
            },
            body: JSON.stringify(data)
        });

        if (response.ok) {
            const result = await response.json();

            // Apply deadline filter on client side
            if (data.deadline_from || data.deadline_to) {
                result.results = result.results.filter(tender => {
                    const deadline = tender.deadline;
                    if (!deadline || deadline === 'N/A') return false;

                    // Parse deadline date (format might be ISO or other)
                    const deadlineDate = new Date(deadline);

                    if (data.deadline_from) {
                        const fromDate = new Date(data.deadline_from);
                        if (deadlineDate < fromDate) return false;
                    }

                    if (data.deadline_to) {
                        const toDate = new Date(data.deadline_to);
                        if (deadlineDate > toDate) return false;
                    }

                    return true;
                });
                result.total = result.results.length;
                result.message = `Found ${result.results.length} tenders matching your criteria`;
            }

            // Store results
            allSearchResults = result.results || [];

            // Sort results by publication date (newest first by default)
            allSearchResults.sort((a, b) => {
                const dateA = new Date(a.publication_date || '1970-01-01');
                const dateB = new Date(b.publication_date || '1970-01-01');
                return dateB - dateA; // Newest first
            });

            // Update result with sorted data
            result.results = allSearchResults;

            // Check if there are more pages
            const currentPage = result.page || 1;
            const totalPages = result.total_pages || 1;
            const hasMore = currentPage < totalPages;

            renderSearchResults(result, hasMore);
        } else {
            const error = await response.json();
            resultsContainer.innerHTML = `<p class="error">${t('common.error')}: ${error.detail}</p>`;
        }
    } catch (error) {
        resultsContainer.innerHTML = `<p class="error">${t('common.error')}</p>`;
    }
}

async function loadMoreTenders() {
    if (!currentSearchParams) {
        alert(t('search.loading'));
        return;
    }

    // Increment page
    currentPage++;

    const loadMoreBtn = document.getElementById('load-more-btn');
    if (loadMoreBtn) {
        loadMoreBtn.disabled = true;
        loadMoreBtn.textContent = t('common.loading');
    }

    try {
        // Add page parameter to search
        const data = {
            ...currentSearchParams,
            page: currentPage
        };

        const response = await fetch('/api/search/tenders', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${authToken}`
            },
            body: JSON.stringify(data)
        });

        if (response.ok) {
            const result = await response.json();

            // Apply deadline filter if needed
            if (data.deadline_from || data.deadline_to) {
                result.results = result.results.filter(tender => {
                    const deadline = tender.deadline;
                    if (!deadline || deadline === 'N/A') return false;

                    const deadlineDate = new Date(deadline);

                    if (data.deadline_from) {
                        const fromDate = new Date(data.deadline_from);
                        if (deadlineDate < fromDate) return false;
                    }

                    if (data.deadline_to) {
                        const toDate = new Date(data.deadline_to);
                        if (deadlineDate > toDate) return false;
                    }

                    return true;
                });
            }

            // Append new results
            if (result.results && result.results.length > 0) {
                allSearchResults = allSearchResults.concat(result.results);

                // Apply current sort order to all results
                const sortOrder = document.getElementById('sort-order') ? document.getElementById('sort-order').value : 'newest';
                allSearchResults.sort((a, b) => {
                    const dateA = new Date(a.publication_date || '1970-01-01');
                    const dateB = new Date(b.publication_date || '1970-01-01');
                    if (sortOrder === 'newest') {
                        return dateB - dateA; // Newest first
                    } else {
                        return dateA - dateB; // Oldest first
                    }
                });

                // Check if there are more pages
                const totalPages = result.total_pages || 1;
                const hasMore = currentPage < totalPages;

                renderSearchResults({
                    results: allSearchResults,
                    total: result.total,
                    page: currentPage,
                    total_pages: totalPages,
                    message: `${t('results.total')} ${result.total} ${t('results.tenders')}`
                }, hasMore);
            } else {
                // No more results
                if (loadMoreBtn) {
                    loadMoreBtn.textContent = t('results.no.more');
                    loadMoreBtn.disabled = true;
                }
            }
        } else {
            alert(t('common.error'));
            if (loadMoreBtn) {
                loadMoreBtn.disabled = false;
                loadMoreBtn.textContent = t('results.load.more.button');
            }
        }
    } catch (error) {
        console.error('Error loading more:', error);
        alert(t('common.error'));
        if (loadMoreBtn) {
            loadMoreBtn.disabled = false;
            loadMoreBtn.textContent = t('results.load.more.button');
        }
    }
}

async function saveAsSubscription() {
    // Prompt user for subscription name
    const subscriptionName = prompt(t('subscriptions.name'));

    if (!subscriptionName || subscriptionName.trim() === '') {
        alert(t('subscriptions.name'));
        return;
    }

    // Collect current filter values from the search form
    const countries = getCheckedValues('country');
    const cpv_codes = getCheckedValues('cpv');
    const keywords = parseCommaList(document.getElementById('search-keywords').value);
    const exclude_keywords = parseCommaList(document.getElementById('search-exclude-keywords').value);

    let min_value = parseInt(document.getElementById('search-min-value').value) || null;
    let max_value = parseInt(document.getElementById('search-max-value').value) || null;

    // Check if any value range checkbox is selected
    const valueRanges = getCheckedValues('value-range');
    if (valueRanges.length > 0) {
        let mins = [], maxs = [];
        for (const r of valueRanges) {
            const [l, u] = r.split('-').map(x => parseInt(x));
            mins.push(l);
            maxs.push(u);
        }
        const aggMin = Math.min(...mins);
        const aggMax = Math.max(...maxs);
        if (!min_value || min_value < aggMin) min_value = aggMin;
        if (!max_value || max_value > aggMax) max_value = aggMax;
    }

    let date_from = document.getElementById('search-date-from').value || null;
    let date_to = document.getElementById('search-date-to').value || null;

    // Prepare subscription data
    const data = {
        name: subscriptionName.trim(),
        countries: countries,
        cpv_codes: cpv_codes,
        keywords: keywords,
        exclude_keywords: exclude_keywords,
        min_value: min_value,
        max_value: max_value,
        date_from: date_from,
        date_to: date_to,
        notify_email: true,  // Default to email notifications
        notify_telegram: false,
        telegram_chat_id: null,
        delivery_time: '12:00',
        delivery_timezone: getBrowserTimezone()
    };

    console.log('Creating subscription with data:', data);

    try {
        // Call POST /api/subscriptions with the filter data
        const response = await fetch('/api/subscriptions/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${authToken}`
            },
            body: JSON.stringify(data)
        });

        if (response.ok) {
            alert(t('msg.subscription.created'));
            // If subscriptions section exists (on subscriptions page or SPA), show and load it
            const subsSection = document.getElementById('subscriptions-section');
            if (typeof showSection === 'function' && subsSection) {
                showSection('subscriptions');
                await loadSubscriptions();
            } else {
                // Navigate to dedicated subscriptions page
                window.location.href = '/subscriptions';
            }
        } else {
            // Clone response to read body twice if needed
            const clone = response.clone();
            let errorMessage = `${t('common.error')} ${response.status}: `;
            try {
                const error = await response.json();
                errorMessage += error.detail || JSON.stringify(error);
            } catch (e) {
                try {
                    errorMessage += await clone.text();
                } catch (e2) {
                    errorMessage += t('common.error');
                }
            }
            // Show error message
            alert(errorMessage);
            console.error('Subscription error:', errorMessage);
        }
    } catch (error) {
        // Show error message
        alert(`${t('common.error')}: ${error.message}`);
        console.error('Network error:', error);
    }
}

async function exportToExcel(event) {
    // Get button element
    const button = event ? event.target : null;
    const originalText = button ? button.textContent : t('search.button.export');

    // Show loading indicator
    if (button) {
        button.disabled = true;
        button.textContent = t('common.loading');
    }

    // Collect current filter values from the search form
    const countries = getCheckedValues('country');
    const cpv_codes = getCheckedValues('cpv');
    const keywords = parseCommaList(document.getElementById('search-keywords').value);
    const exclude_keywords = parseCommaList(document.getElementById('search-exclude-keywords').value);

    let min_value = parseInt(document.getElementById('search-min-value').value) || null;
    let max_value = parseInt(document.getElementById('search-max-value').value) || null;

    // Check if any value range checkbox is selected
    const valueRanges = getCheckedValues('value-range');
    if (valueRanges.length > 0) {
        const range = valueRanges[0].split('-');
        if (!min_value) min_value = parseInt(range[0]);
        if (!max_value) max_value = parseInt(range[1]);
    }

    let date_from = document.getElementById('search-date-from').value || null;
    let date_to = document.getElementById('search-date-to').value || null;

    // Check if any date range radio button is selected
    const dateRanges = getCheckedValues('date-range');
    if (dateRanges.length > 0 && dateRanges[0] !== '' && !date_from) {
        const today = new Date();
        const range = dateRanges[0];

        if (range === 'today') {
            date_from = today.toISOString().split('T')[0];
            date_to = today.toISOString().split('T')[0];
        } else if (range === 'week') {
            const weekAgo = new Date(today);
            weekAgo.setDate(today.getDate() - 7);
            date_from = weekAgo.toISOString().split('T')[0];
            date_to = today.toISOString().split('T')[0];
        } else if (range === 'month') {
            const monthAgo = new Date(today);
            monthAgo.setDate(today.getDate() - 30);
            date_from = monthAgo.toISOString().split('T')[0];
            date_to = today.toISOString().split('T')[0];
        } else if (range === 'quarter') {
            const quarterAgo = new Date(today);
            quarterAgo.setDate(today.getDate() - 90);
            date_from = quarterAgo.toISOString().split('T')[0];
            date_to = today.toISOString().split('T')[0];
        }
    }
    // Default to last 30 days if no dates provided
    if (!date_from && !date_to) {
        const today = new Date();
        const monthAgo = new Date(today);
        monthAgo.setDate(today.getDate() - 30);
        date_from = monthAgo.toISOString().split('T')[0];
        date_to = today.toISOString().split('T')[0];
    }

    // Prepare request data
    const data = {
        countries: countries,
        cpv_codes: cpv_codes,
        keywords: keywords,
        exclude_keywords: exclude_keywords,
        min_value: min_value,
        max_value: max_value,
        date_from: date_from,
        date_to: date_to,
        lang: (typeof currentLanguage !== 'undefined' ? currentLanguage : 'en'),
        page: 1,
        limit: 100  // Will be ignored by export endpoint, but required by schema
    };

    console.log('Exporting to Excel with filters:', data);

    try {
        // Call export API endpoint
        const response = await fetch('/api/search/export-excel', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${authToken}`
            },
            body: JSON.stringify(data)
        });

        if (response.ok) {
            // Get the filename from Content-Disposition header
            const contentDisposition = response.headers.get('Content-Disposition');
            let filename = 'TED_Tenders.xlsx';
            if (contentDisposition) {
                const filenameMatch = contentDisposition.match(/filename="?(.+)"?/);
                if (filenameMatch) {
                    filename = filenameMatch[1];
                }
            }

            // Download the file
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = filename;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);

            alert(t('common.success'));
        } else {
            const error = await response.json();
            alert(`${t('common.error')}: ${error.detail}`);
            console.error('Excel export error:', error);
        }
    } catch (error) {
        alert(`${t('common.error')}: ${error.message}`);
        console.error('Network error:', error);
    } finally {
        // Restore button state
        if (button) {
            button.disabled = false;
            button.textContent = originalText;
        }
    }
}

async function translateAndRenderResults(result) {
    const resultsContainer = document.getElementById('search-results');

    if (!result.results || result.results.length === 0) {
        resultsContainer.innerHTML = '<p>Тендеры не найдены по заданным критериям.</p>';
        return;
    }

    // Translate all tenders
    for (let i = 0; i < result.results.length; i++) {
        const tender = result.results[i];

        // Show progress
        resultsContainer.innerHTML = `<p>Перевод тендера ${i + 1} из ${result.results.length}...</p>`;

        // Translate title and description
        if (tender.title && tender.title !== 'No title') {
            tender.title_ru = await translateText(tender.title);
        }

        if (tender.description && tender.description !== tender.title) {
            tender.description_ru = await translateText(tender.description);
        }

        if (tender.buyer_name && tender.buyer_name !== 'N/A') {
            tender.buyer_name_ru = await translateText(tender.buyer_name);
        }

        if (tender.contract_nature) {
            tender.contract_nature_ru = await translateText(tender.contract_nature);
        }

        // Small delay to avoid rate limiting
        await new Promise(resolve => setTimeout(resolve, 100));
    }

    // Render translated results
    renderSearchResults(result);
}

// Helper function to get language names
function getLangName(code) {
    const langMap = {
        'RUS': 'Русский',
        'ENG': 'English',
        'DEU': 'Deutsch',
        'FRA': 'Français',
        'SPA': 'Español',
        'ITA': 'Italiano',
        'POL': 'Polski',
        'NLD': 'Nederlands',
        'POR': 'Português',
        'SWE': 'Svenska',
        'DAN': 'Dansk',
        'FIN': 'Suomi',
        'CES': 'Čeština',
        'HUN': 'Magyar',
        'RON': 'Română',
        'BUL': 'Български',
        'ELL': 'Ελληνικά',
        'HRV': 'Hrvatski',
        'SLK': 'Slovenčina',
        'SLV': 'Slovenščina',
        'EST': 'Eesti',
        'LAV': 'Latviešu',
        'LIT': 'Lietuvių',
        'MLT': 'Malti',
        'GLE': 'Gaeilge'
    };
    return langMap[code] || code;
}

function getCountryName(code) {
    const countryMap = {
        'AUT': 'Австрия',
        'BEL': 'Бельгия',
        'BGR': 'Болгария',
        'HRV': 'Хорватия',
        'CYP': 'Кипр',
        'CZE': 'Чехия',
        'DNK': 'Дания',
        'EST': 'Эстония',
        'FIN': 'Финляндия',
        'FRA': 'Франция',
        'DEU': 'Германия',
        'GRC': 'Греция',
        'HUN': 'Венгрия',
        'IRL': 'Ирландия',
        'ITA': 'Италия',
        'LVA': 'Латвия',
        'LTU': 'Литва',
        'LUX': 'Люксембург',
        'MLT': 'Мальта',
        'NLD': 'Нидерланды',
        'POL': 'Польша',
        'PRT': 'Португалия',
        'ROU': 'Румыния',
        'SVK': 'Словакия',
        'SVN': 'Словения',
        'ESP': 'Испания',
        'SWE': 'Швеция',
        'GBR': 'Великобритания',
        'NOR': 'Норвегия',
        'ISL': 'Исландия',
        'LIE': 'Лихтенштейн',
        'CHE': 'Швейцария'
    };
    return countryMap[code] || code;
}

function formatBudget(value, currency) {
    // Форматирование числа с разделителями тысяч
    const formatted = new Intl.NumberFormat('ru-RU', {
        minimumFractionDigits: 0,
        maximumFractionDigits: 2
    }).format(value);

    return `${formatted} ${currency}`;
}

function renderSearchResults(result, hasMore = true) {
    const container = document.getElementById('search-results');
    const sortContainer = document.getElementById('sort-container');

    if (!result.results || result.results.length === 0) {
        container.innerHTML = `<p>${t('search.no.results')}</p>`;
        if (sortContainer) sortContainer.style.display = 'none';
        return;
    }

    // Show sort container
    if (sortContainer) sortContainer.style.display = 'block';

    // Calculate result info - use new pagination data from server
    const totalResults = result.total || result.results.length;
    const currentPage = result.page || 1;
    const totalPages = result.total_pages || 1;
    const showingCount = result.results.length;

    // Calculate range of results being shown
    const startIdx = ((currentPage - 1) * 100) + 1;
    const endIdx = startIdx + showingCount - 1;

    // Get current sort order for display text
    const sortOrder = document.getElementById('sort-order') ? document.getElementById('sort-order').value : 'newest';
    const sortText = sortOrder === 'newest' ? t('sort.newest') : t('sort.oldest');

    const html = `
        <div style="background: #e3f2fd; padding: 15px; border-radius: 8px; margin-bottom: 20px; border-left: 4px solid #2196f3;">
            <h3 style="margin: 0 0 5px 0; color: #1976d2;">${t('results.title')}</h3>
            <p style="margin: 0; font-size: 16px;">
                <strong>${t('results.total')}</strong> ${totalResults} ${t('results.tenders')} (${t('results.sorted')} ${sortText})<br>
                <strong>${t('results.shown')}</strong> ${startIdx}-${endIdx} (${t('results.page')} ${currentPage} ${t('results.of')} ${totalPages})
                ${hasMore ? `<br><small style="color: #666;">${t('results.load.more')}</small>` : ''}
            </p>
        </div>
        <div class="tender-results">
            ${result.results.map(tender => `
                <div class="tender-card">
                    <h4>${tender.title || 'No title'}</h4>

                    <div class="tender-details">
                        <div class="tender-detail-item">
                            <span class="detail-label">${t('tender.notice.id')}</span>
                            <span class="detail-value"><strong>${tender.notice_id}</strong></span>
                        </div>

                        ${tender.form_type && tender.form_type !== 'N/A' ? `
                            <div class="tender-detail-item">
                                <span class="detail-label">${t('tender.type')}</span>
                                <span class="detail-value">${tender.form_type === 'competition' ? t('tender.type.competition') : tender.form_type === 'result' ? t('tender.type.result') : tender.form_type}</span>
                            </div>
                        ` : ''}

                        <div class="tender-detail-item">
                            <span class="detail-label">${t('tender.publication.date')}</span>
                            <span class="detail-value"><strong style="color: #667eea;">${tender.publication_date || t('tender.not.available')}</strong></span>
                        </div>

                        ${tender.deadline ? `
                            <div class="tender-detail-item">
                                <span class="detail-label">${t('tender.deadline')}</span>
                                <span class="detail-value"><strong style="color: #e74c3c;">${tender.deadline}</strong></span>
                            </div>
                        ` : ''}

                        ${tender.estimated_value && tender.currency ? `
                            <div class="tender-detail-item">
                                <span class="detail-label">${t('tender.budget')}</span>
                                <span class="detail-value"><strong style="color: #27ae60;">${formatBudget(tender.estimated_value, tender.currency)}</strong></span>
                            </div>
                        ` : ''}

                        <div style="margin-top: 15px; padding-top: 15px; border-top: 2px solid #e0e0e0;">
                            <h5 style="margin: 0 0 10px 0; color: #667eea;">${t('tender.buyer.info')}</h5>

                            <div class="tender-detail-item">
                                <span class="detail-label">${t('tender.buyer.name')}</span>
                                <span class="detail-value">${tender.buyer_name || t('tender.not.specified')}</span>
                            </div>

                            ${tender.buyer_country ? `
                                <div class="tender-detail-item">
                                    <span class="detail-label">${t('tender.buyer.country')}</span>
                                    <span class="detail-value">${getCountryName(tender.buyer_country)}</span>
                                </div>
                            ` : ''}

                            ${tender.performance_country && tender.performance_country !== tender.buyer_country ? `
                                <div class="tender-detail-item">
                                    <span class="detail-label">${t('tender.performance.country')}</span>
                                    <span class="detail-value">${getCountryName(tender.performance_country)}</span>
                                </div>
                            ` : ''}
                        </div>

                        ${tender.description ? `
                            <div style="margin-top: 15px; padding-top: 15px; border-top: 2px solid #e0e0e0;">
                                <h5 style="margin: 0 0 10px 0; color: #667eea;">${t('tender.description')}</h5>
                                <div style="font-size: 0.9em; color: #555; line-height: 1.5;">
                                    ${tender.description}
                                </div>
                            </div>
                        ` : ''}

                        <div style="margin-top: 10px; padding: 10px; background: #f8f9fa; border-radius: 4px; font-size: 0.9em; color: #666;">
                            <strong>${t('tender.full.info')}</strong> ${t('tender.full.info.text')}
                        </div>
                    </div>

                    <div class="tender-actions" style="display: flex; gap: 10px; flex-wrap: wrap; margin-top: 15px;">
                        ${tender.html_url ? `
                            <a href="${tender.html_url}" target="_blank" class="btn-primary" style="flex: 1; min-width: 200px;">
                                ${t('tender.open.ted')}
                            </a>
                        ` : ''}
                        ${tender.pdf_url ? `
                            <a href="${tender.pdf_url}" target="_blank" class="btn-secondary" style="flex: 1; min-width: 200px;">
                                ${t('tender.download.pdf')}
                            </a>
                        ` : ''}
                        ${tender.all_pdf_links && Object.keys(tender.all_pdf_links).length > 1 ? `
                            <details style="flex: 1; min-width: 200px;">
                                <summary class="btn-secondary" style="cursor: pointer; list-style: none;">
                                    ${t('tender.pdf.languages')} (${Object.keys(tender.all_pdf_links).length})
                                </summary>
                                <div style="margin-top: 10px; display: flex; flex-direction: column; gap: 5px;">
                                    ${Object.entries(tender.all_pdf_links).map(([lang, url]) => `
                                        <a href="${url}" target="_blank" class="btn-secondary" style="font-size: 0.9em;">
                                            ${getLangName(lang)} PDF
                                        </a>
                                    `).join('')}
                                </div>
                            </details>
                        ` : ''}
                    </div>
                </div>
            `).join('')}
        </div>
        ${hasMore && result.results.length === 100 ? `
            <div style="text-align: center; margin-top: 30px;">
                <button id="load-more-btn" class="btn-primary" onclick="loadMoreTenders()" style="padding: 15px 40px; font-size: 16px;">
                    ${t('results.load.more.100')}
                </button>
            </div>
        ` : ''}
    `;

    container.innerHTML = html;
}

// Admin Functions
async function sendNotificationsToAll() {
    if (!confirm(t('admin.notifications.description'))) {
        return;
    }

    const resultDiv = document.getElementById('admin-result');
    resultDiv.innerHTML = `<p style="color: #667eea;">${t('admin.notifications.sending')}</p>`;

    try {
        const response = await fetch('/api/admin/send-notifications', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${authToken}`
            },
            body: JSON.stringify({
                test_mode: false
            })
        });

        if (response.ok) {
            const result = await response.json();
            resultDiv.innerHTML = `
                <div style="background: #d4edda; color: #155724; padding: 15px; border-radius: 5px; margin-top: 10px;">
                    <h4>${t('admin.notifications.sent')}</h4>
                    <p><strong>${t('admin.notifications.total.sent')}</strong> ${result.total_sent}</p>
                    <p><strong>${t('admin.notifications.errors')}</strong> ${result.total_failed}</p>
                </div>
            `;
        } else {
            const error = await response.json();
            resultDiv.innerHTML = `<p style="color: #e74c3c;">${t('common.error')}: ${error.detail}</p>`;
        }
    } catch (error) {
        resultDiv.innerHTML = `<p style="color: #e74c3c;">${t('common.error')}: ${error.message}</p>`;
    }
}

async function sendTestEmail() {
    const email = prompt(t('admin.email.from'), currentUser.email);
    if (!email) return;

    const resultDiv = document.getElementById('admin-result');
    resultDiv.innerHTML = `<p style="color: #667eea;">${t('admin.notifications.sending')}</p>`;

    try {
        const response = await fetch('/api/admin/test-email', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${authToken}`
            },
            body: JSON.stringify({
                email: email,
                subscription_name: 'Тестовая подписка',
                tender_count: 3
            })
        });

        if (response.ok) {
            const result = await response.json();
            resultDiv.innerHTML = `
                <div style="background: #d4edda; color: #155724; padding: 15px; border-radius: 5px; margin-top: 10px;">
                    <h4>${result.message}</h4>
                    <p>${t('common.success')}</p>
                </div>
            `;
        } else {
            const error = await response.json();
            resultDiv.innerHTML = `<p style="color: #e74c3c;">${t('common.error')}: ${error.detail}</p>`;
        }
    } catch (error) {
        resultDiv.innerHTML = `<p style="color: #e74c3c;">${t('common.error')}: ${error.message}</p>`;
    }
}

async function sendSingleSubscriptionTest() {
    const username = (document.getElementById('single-test-username')?.value || '').trim();
    if (!username) {
        const resultDiv = document.getElementById('admin-result');
        resultDiv.innerHTML = `<p style="color: #e74c3c;">Укажите username пользователя</p>`;
        return;
    }
    const subscriptionIdRaw = (document.getElementById('single-test-subscription-id')?.value || '').trim();
    const targetEmail = (document.getElementById('single-test-email')?.value || '').trim();

    const payload = {
        username: username.trim(),
        email: targetEmail ? targetEmail.trim() : null
    };
    if (subscriptionIdRaw && subscriptionIdRaw.trim()) {
        const idValue = parseInt(subscriptionIdRaw.trim(), 10);
        if (!Number.isNaN(idValue)) payload.subscription_id = idValue;
    }

    const resultDiv = document.getElementById('admin-result');
    resultDiv.innerHTML = `<p style="color: #667eea;">Отправка теста одной подборки...</p>`;

    try {
        const response = await fetch('/api/admin/test-subscription-export', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${authToken}`
            },
            body: JSON.stringify(payload)
        });
        const result = await response.json().catch(() => ({}));
        if (response.ok) {
            resultDiv.innerHTML = `
                <div style="background: #d4edda; color: #155724; padding: 15px; border-radius: 5px; margin-top: 10px;">
                    <h4>Тест отправлен</h4>
                    <p><strong>Пользователь:</strong> ${result.username}</p>
                    <p><strong>Подборка:</strong> ${result.subscription_name} (#${result.subscription_id})</p>
                    <p><strong>Тендеров в выгрузке:</strong> ${result.tenders_count}</p>
                    <p><strong>Email:</strong> ${result.email}</p>
                </div>
            `;
        } else {
            resultDiv.innerHTML = `<p style="color: #e74c3c;">${t('common.error')}: ${result.detail || response.status}</p>`;
        }
    } catch (error) {
        resultDiv.innerHTML = `<p style="color: #e74c3c;">${t('common.error')}: ${error.message}</p>`;
    }
}

function fillAdminTestTargets() {
    const emailEl = document.getElementById('admin-test-email');
    const telegramEl = document.getElementById('admin-test-telegram');
    const singleTestEmail = document.getElementById('single-test-email');
    const singleTestUsername = document.getElementById('single-test-username');
    if (emailEl && !emailEl.value) {
        emailEl.value = currentUser?.email || '';
    }
    if (telegramEl && !telegramEl.value) {
        telegramEl.value = currentUser?.username ? `@${currentUser.username}` : '';
    }
    if (singleTestEmail && !singleTestEmail.value) {
        singleTestEmail.value = currentUser?.email || '';
    }
    if (singleTestUsername && !singleTestUsername.value) {
        singleTestUsername.value = 'wer';
    }
}

function setAdminTestResult(ok, message) {
    const resultDiv = document.getElementById('admin-test-result');
    if (!resultDiv) return;
    if (ok) {
        resultDiv.innerHTML = `
            <div style="background: #d4edda; color: #155724; padding: 10px; border-radius: 5px; border: 1px solid #c3e6cb;">
                ${message}
            </div>
        `;
    } else {
        resultDiv.innerHTML = `
            <div style="background: #f8d7da; color: #721c24; padding: 10px; border-radius: 5px; border: 1px solid #f5c6cb;">
                ${message}
            </div>
        `;
    }
}

async function sendAdminSelfEmailTest() {
    const email = (document.getElementById('admin-test-email')?.value || '').trim();
    if (!email) {
        setAdminTestResult(false, 'Укажите Email для теста');
        return;
    }
    setAdminTestResult(true, 'Отправка тестового Email...');
    try {
        const response = await fetch('/api/admin/delivery-self-test', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${authToken}`
            },
            body: JSON.stringify({
                email: email,
                lang: currentLanguage || 'ru'
            })
        });
        const data = await response.json().catch(() => ({}));
        if (response.ok) {
            if (data?.email?.sent) {
                setAdminTestResult(true, `Тестовое письмо отправлено на ${email}`);
            } else {
                setAdminTestResult(false, `${t('common.error')}: отправка на ${email} не выполнена`);
            }
        } else {
            setAdminTestResult(false, `${t('common.error')}: ${data.detail || response.status}`);
        }
    } catch (error) {
        setAdminTestResult(false, `${t('common.error')}: ${error.message}`);
    }
}

async function sendAdminSelfTelegramTest() {
    const chat_ref = (document.getElementById('admin-test-telegram')?.value || '').trim();
    if (!chat_ref) {
        setAdminTestResult(false, 'Укажите Telegram @username или chat_id');
        return;
    }
    setAdminTestResult(true, 'Отправка тестового Telegram...');
    try {
        const resp = await fetch('/api/admin/delivery-self-test', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${authToken}`
            },
            body: JSON.stringify({
                chat_ref,
                lang: currentLanguage || 'ru'
            })
        });
        const data = await resp.json().catch(() => ({}));
        if (resp.ok && data?.telegram?.sent && data?.telegram?.file_sent) {
            const finalTarget = data?.telegram?.target || chat_ref;
            setAdminTestResult(true, `Тестовое сообщение и Excel отправлены в ${finalTarget}`);
        } else if (resp.ok && data?.telegram?.sent && !data?.telegram?.file_sent) {
            const finalTarget = data?.telegram?.target || chat_ref;
            setAdminTestResult(false, `${t('common.error')}: сообщение отправлено в ${finalTarget}, но Excel не отправлен`);
        } else {
            const detail = data?.telegram?.detail || data?.detail || data?.status || resp.status;
            setAdminTestResult(false, `${t('common.error')}: ${detail}`);
        }
    } catch (e) {
        setAdminTestResult(false, `${t('common.error')}: ${e.message}`);
    }
}

async function loadAdminStats() {
    try {
        const response = await fetch('/api/admin/subscriptions-summary', {
            headers: {'Authorization': `Bearer ${authToken}`}
        });

        if (response.ok) {
            const stats = await response.json();
            document.getElementById('admin-stats').innerHTML = `
                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin-top: 15px;">
                    <div style="background: #667eea; color: white; padding: 15px; border-radius: 8px;">
                        <h3 style="margin: 0 0 5px 0; font-size: 2em;">${stats.total_subscriptions}</h3>
                        <p style="margin: 0; opacity: 0.9;">${t('admin.subscriptions.active')}</p>
                    </div>
                    <div style="background: #27ae60; color: white; padding: 15px; border-radius: 8px;">
                        <h3 style="margin: 0 0 5px 0; font-size: 2em;">${stats.active_subscriptions}</h3>
                        <p style="margin: 0; opacity: 0.9;">${t('subscriptions.active')}</p>
                    </div>
                    <div style="background: #3498db; color: white; padding: 15px; border-radius: 8px;">
                        <h3 style="margin: 0 0 5px 0; font-size: 2em;">${stats.email_notifications_enabled}</h3>
                        <p style="margin: 0; opacity: 0.9;">${t('admin.subscriptions.email')}</p>
                    </div>
                    <div style="background: #9b59b6; color: white; padding: 15px; border-radius: 8px;">
                        <h3 style="margin: 0 0 5px 0; font-size: 2em;">${stats.telegram_notifications_enabled}</h3>
                        <p style="margin: 0; opacity: 0.9;">${t('admin.subscriptions.telegram')}</p>
                    </div>
                </div>
            `;
        }
    } catch (error) {
        console.error('Failed to load admin stats:', error);
    }
}

// User Management Functions
async function loadUsers() {
    try {
        const response = await fetch('/api/admin/users', {
            headers: {'Authorization': `Bearer ${authToken}`}
        });

        if (response.ok) {
            const users = await response.json();
            adminUsersCache = Array.isArray(users) ? users : [];
            renderUsers(adminUsersCache);
        }
    } catch (error) {
        console.error('Failed to load users:', error);
    }
}

function ensureAdminUserModal() {
    let modal = document.getElementById('admin-user-modal');
    if (modal) return modal;
    modal = document.createElement('div');
    modal.id = 'admin-user-modal';
    modal.style.cssText = 'display:none; position:fixed; inset:0; background:rgba(15,23,42,0.42); z-index:9999; align-items:center; justify-content:center; padding:16px;';
    modal.innerHTML = `
        <div style="background:#fff; width:min(980px, 96vw); max-height:90vh; overflow:auto; border-radius:12px; box-shadow:0 18px 45px rgba(0,0,0,0.24); border:1px solid #d9dee3;">
            <div style="display:flex; justify-content:space-between; align-items:center; padding:12px 14px; border-bottom:1px solid #e5e7eb; position:sticky; top:0; background:#fff; z-index:2;">
                <h3 id="admin-user-modal-title" style="margin:0;">Редактирование пользователя</h3>
                <button type="button" onclick="closeAdminUserModal()" style="border:none; background:#eef2ff; color:#334155; border-radius:8px; padding:6px 10px; cursor:pointer;">Закрыть</button>
            </div>
            <div id="admin-user-modal-body" style="padding:14px;"></div>
        </div>
    `;
    modal.addEventListener('click', (e) => {
        if (e.target === modal) {
            closeAdminUserModal();
        }
    });
    document.body.appendChild(modal);
    return modal;
}

// Telegram Settings Functions
async function loadTelegramSettings() {
    try {
        const response = await fetch('/api/admin/telegram-settings', {
            headers: {'Authorization': `Bearer ${authToken}`}
        });
        const statusDiv = document.getElementById('telegram-settings-status');
        if (response.ok) {
            const data = await response.json();
            if (data.configured) {
                statusDiv.innerHTML = `
                    <div style="background: #d4edda; color: #155724; padding: 10px; border-radius: 5px; border: 1px solid #c3e6cb;">
                        <strong>Telegram бот настроен</strong><br>
                        <small>Бот: @${data.settings.bot_username}</small>
                    </div>
                `;
            } else {
                statusDiv.innerHTML = `
                    <div style="background: #fff3cd; color: #856404; padding: 10px; border-radius: 5px; border: 1px solid #ffc107;">
                        <strong>Telegram не настроен</strong>
                    </div>
                `;
            }
        }
    } catch (e) {}
}

function showTelegramSettingsForm() {
    document.getElementById('telegram-settings-form').style.display = 'block';
    document.getElementById('btn-show-telegram-form').style.display = 'none';
}

function hideTelegramSettingsForm() {
    document.getElementById('telegram-settings-form').style.display = 'none';
    document.getElementById('btn-show-telegram-form').style.display = 'block';
}

async function saveTelegramSettings(event) {
    event.preventDefault();
    const bot_username = document.getElementById('tg-bot-username').value.trim().replace(/^@/, '');
    const bot_token = document.getElementById('tg-bot-token').value.trim();
    try {
        const resp = await fetch('/api/admin/telegram-settings', {
            method: 'POST',
            headers: {'Content-Type': 'application/json','Authorization': `Bearer ${authToken}`},
            body: JSON.stringify({bot_username, bot_token})
        });
        if (resp.ok) {
            alert(t('common.success'));
            hideTelegramSettingsForm();
            await loadTelegramSettings();
        } else {
            const err = await resp.json();
            alert(`${t('common.error')}: ${err.detail || 'Failed to save Telegram settings'}`);
        }
    } catch (e) {
        alert(t('common.error'));
    }
}

async function sendTestTelegram() {
    const chat_ref = prompt('Введите ваш Telegram @username или chat_id для теста', '@yourusername');
    if (!chat_ref) return;
    try {
        const resp = await fetch('/api/admin/telegram-test', {
            method: 'POST',
            headers: {'Content-Type': 'application/json','Authorization': `Bearer ${authToken}`},
            body: JSON.stringify({chat_ref, subscription_name: 'Test Telegram', tender_count: 2, lang: currentLanguage || 'ru'})
        });
        const data = await resp.json();
        if (data.status === 'ok') {
            if (data.file_sent) {
                alert(`${t('common.success')}: ${data.chat_ref || chat_ref} (Excel отправлен)`);
            } else {
                alert(`${t('common.error')}: сообщение отправлено, но Excel не отправлен`);
            }
        } else {
            alert(`${t('common.error')}: ${data.detail || 'Telegram test failed'}`);
        }
    } catch (e) {
        alert(t('common.error'));
    }
}
function renderUsers(users) {
    const container = document.getElementById('users-list');

    if (users.length === 0) {
        container.innerHTML = `<p>${t('admin.users.loading')}</p>`;
        return;
    }

    const rowStyle = 'padding: 8px 10px; font-size: 0.92em; border-bottom: 1px solid #dee2e6;';
    container.innerHTML = `
        <table style="width: 100%; border-collapse: collapse;">
            <thead>
                <tr style="background: #f8f9fa; border-bottom: 2px solid #dee2e6;">
                    <th style="${rowStyle} text-align: left;">${t('admin.users.table.username')}</th>
                    <th style="${rowStyle} text-align: left;">${t('admin.users.table.email')}</th>
                    <th style="${rowStyle} text-align: left;">${t('admin.users.table.company')}</th>
                    <th style="${rowStyle} text-align: center;">${t('admin.users.table.subscriptions')}</th>
                    <th style="${rowStyle} text-align: center;">${t('admin.users.table.role')}</th>
                    <th style="${rowStyle} text-align: center;">${t('admin.users.table.status')}</th>
                    <th style="${rowStyle} text-align: center;">Trial</th>
                    <th style="${rowStyle} text-align: center;">Инструменты</th>
                </tr>
            </thead>
            <tbody>
                ${users.map(user => `
                    <tr style="border-bottom: 1px solid #dee2e6;">
                        <td style="${rowStyle}">
                            <button type="button" onclick="openAdminUserModal(${user.id})" style="border:none; background:transparent; color:#2563eb; cursor:pointer; font-weight:600; padding:0;">${escapeHtml(user.username)}</button>
                        </td>
                        <td style="${rowStyle}">${user.email}</td>
                        <td style="${rowStyle}">${user.company_name || '-'}</td>
                        <td style="${rowStyle} text-align: center;">${user.subscriptions_count}</td>
                        <td style="${rowStyle} text-align: center;">
                            ${user.is_admin ? `<span style="background: #e74c3c; color: white; padding: 2px 8px; border-radius: 3px; font-size: 0.85em;">${t('admin.users.role.admin')}</span>` : `<span style="background: #95a5a6; color: white; padding: 2px 8px; border-radius: 3px; font-size: 0.85em;">${t('admin.users.role.user')}</span>`}
                        </td>
                        <td style="${rowStyle} text-align: center;">
                            ${user.is_active ? `<span style="color: #27ae60;">${t('admin.users.status.active')}</span>` : `<span style="color: #e74c3c;">${t('admin.users.status.inactive')}</span>`}
                        </td>
                        <td style="${rowStyle} text-align: center;">
                            ${user.trial_unlocked ? '<span style="color:#16a34a;">Unlocked</span>' : `<span style="color:${user.trial_days_left > 0 ? '#2563eb' : '#dc2626'};">${user.trial_days_left}d</span>`}
                        </td>
                        <td style="${rowStyle} text-align: center;">
                            <button type="button" onclick="openAdminUserModal(${user.id})" style="background: #3498db; color: white; border: none; padding: 5px 10px; border-radius: 3px; cursor: pointer; margin-right: 5px;">Открыть</button>
                            <button onclick="deleteUser(${user.id})" style="background: #e74c3c; color: white; border: none; padding: 5px 10px; border-radius: 3px; cursor: pointer;">${t('admin.users.delete')}</button>
                        </td>
                    </tr>
                `).join('')}
            </tbody>
        </table>
    `;
}

function escapeHtml(value) {
    return String(value ?? '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;');
}

async function openAdminUserModal(userId) {
    selectedAdminUserId = userId;
    const modal = ensureAdminUserModal();
    modal.style.display = 'flex';
    await renderUserEditor();
}

function closeAdminUserModal() {
    const modal = document.getElementById('admin-user-modal');
    if (modal) modal.style.display = 'none';
}

async function renderUserEditor() {
    const panel = document.getElementById('admin-user-modal-body');
    const title = document.getElementById('admin-user-modal-title');
    if (!panel) return;
    if (!selectedAdminUserId) {
        panel.innerHTML = `<p style="margin:0; color:#6c757d;">Выберите пользователя в таблице</p>`;
        return;
    }
    try {
        const response = await fetch(`/api/admin/users/${selectedAdminUserId}`, {
            headers: {'Authorization': `Bearer ${authToken}`}
        });
        if (!response.ok) {
            panel.innerHTML = `<p style="color:#dc3545;">${mapApiError(t('common.error'))}</p>`;
            return;
        }
        const user = await response.json();
        if (title) {
            title.textContent = `Пользователь: ${user.username}`;
        }
        panel.innerHTML = `
            <div style="margin-bottom:10px; color:#64748b;">Если доступ пользователя заблокирован или не работает — поддержка: <a href="mailto:${SUPPORT_EMAIL}">${SUPPORT_EMAIL}</a></div>
            <div class="form-group">
                <label>Email</label>
                <input type="email" id="admin-edit-email" value="${escapeHtml(user.email)}">
            </div>
            <div class="form-group">
                <label>Username</label>
                <input type="text" id="admin-edit-username" value="${escapeHtml(user.username)}">
            </div>
            <div class="form-group">
                <label>Язык пользователя</label>
                <select id="admin-edit-lang">
                    <option value="en" ${user.preferred_language === 'en' ? 'selected' : ''}>English</option>
                    <option value="ru" ${user.preferred_language === 'ru' ? 'selected' : ''}>Русский</option>
                </select>
            </div>
            <div class="form-group">
                <label>Компания</label>
                <input type="text" id="admin-edit-company" value="${escapeHtml(user.company_name || '')}">
            </div>
            <div class="form-group">
                <label>Новый пароль</label>
                <input type="password" id="admin-edit-password" placeholder="Оставьте пустым чтобы не менять">
            </div>
            <div style="display:flex; gap:18px; margin:8px 0 12px 0; flex-wrap:wrap;">
                <label><input type="checkbox" id="admin-edit-active" ${user.is_active ? 'checked' : ''}> Активен</label>
                <label><input type="checkbox" id="admin-edit-is-admin" ${user.is_admin ? 'checked' : ''}> Администратор</label>
                <label><input type="checkbox" id="admin-edit-trial-unlocked" ${user.trial_unlocked ? 'checked' : ''}> Trial разблокирован вручную</label>
            </div>
            <div style="margin-bottom:10px; color:${user.trial_days_left > 0 ? '#2563eb' : '#dc2626'};">Осталось дней trial: ${user.trial_days_left}</div>
            <div style="display:flex; gap:10px; flex-wrap:wrap;">
                <button class="btn-primary" type="button" onclick="saveSelectedUserProfile()">Сохранить пользователя</button>
                <button class="btn-secondary" type="button" onclick="resetSelectedUserPassword()">Сбросить пароль в поле</button>
            </div>
            <hr style="margin:14px 0;">
            <h4 style="margin:0 0 8px 0;">Подписки пользователя (${user.subscriptions.length})</h4>
            <div style="display:flex; flex-direction:column; gap:10px;">
                ${user.subscriptions.length === 0 ? '<p style="color:#6c757d;">Подписок нет</p>' : user.subscriptions.map(sub => `
                    <div style="border:1px solid #dee2e6; border-radius:8px; padding:10px; background:#fff;">
                        <div style="font-weight:600; margin-bottom:8px;">#${sub.id} — ${escapeHtml(sub.name)}</div>
                        <div class="form-group">
                            <label>Название подписки</label>
                            <input type="text" id="admin-sub-name-${sub.id}" value="${escapeHtml(sub.name)}">
                        </div>
                        <div class="form-row">
                            <div class="form-group">
                                <label>Время</label>
                                <input type="text" id="admin-sub-time-${sub.id}" value="${escapeHtml(sub.delivery_time || '12:00')}" placeholder="12:00">
                            </div>
                            <div class="form-group">
                                <label>Timezone</label>
                                <input type="text" id="admin-sub-tz-${sub.id}" value="${escapeHtml(sub.delivery_timezone || 'UTC')}">
                            </div>
                        </div>
                        <div class="form-row">
                            <div class="form-group">
                                <label>Email получателя</label>
                                <input type="email" id="admin-sub-email-${sub.id}" value="${escapeHtml(sub.notification_email || '')}">
                            </div>
                            <div class="form-group">
                                <label>Telegram (@username/chat_id)</label>
                                <input type="text" id="admin-sub-tg-${sub.id}" value="${escapeHtml(sub.telegram_username || sub.telegram_chat_id || '')}">
                            </div>
                        </div>
                        <div style="display:flex; gap:14px; flex-wrap:wrap; margin-bottom:10px;">
                            <label><input type="checkbox" id="admin-sub-active-${sub.id}" ${sub.is_active ? 'checked' : ''}> Подписка активна</label>
                            <label><input type="checkbox" id="admin-sub-ne-${sub.id}" ${sub.notify_email ? 'checked' : ''}> Email уведомления</label>
                            <label><input type="checkbox" id="admin-sub-nt-${sub.id}" ${sub.notify_telegram ? 'checked' : ''}> Telegram уведомления</label>
                        </div>
                        <div style="display:flex; gap:8px; flex-wrap:wrap;">
                            <button class="btn-primary" type="button" onclick="saveAdminSubscriptionRow(${sub.id})">Сохранить</button>
                            <button class="btn-secondary" type="button" onclick="triggerAdminSubscriptionSend(${sub.id})">Тест отправки</button>
                            <button class="btn-delete" type="button" onclick="deleteAdminSubscription(${sub.id})">Удалить</button>
                        </div>
                    </div>
                `).join('')}
            </div>
            <div id="admin-user-editor-status" style="margin-top:10px;"></div>
        `;
    } catch (error) {
        panel.innerHTML = `<p style="color:#dc3545;">${mapApiError(t('common.error'))}</p>`;
    }
}

function showCreateUserForm() {
    document.getElementById('create-user-form').style.display = 'block';
}

function hideCreateUserForm() {
    document.getElementById('create-user-form').style.display = 'none';
    document.getElementById('new-user-form').reset();
}

async function createNewUser(event) {
    event.preventDefault();

    const data = {
        email: document.getElementById('new-user-email').value,
        username: document.getElementById('new-user-username').value,
        password: document.getElementById('new-user-password').value,
        company_name: document.getElementById('new-user-company').value || null,
        is_admin: document.getElementById('new-user-admin').checked
    };

    try {
        const response = await fetch('/api/admin/users', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${authToken}`
            },
            body: JSON.stringify(data)
        });

        if (response.ok) {
            alert(t('msg.user.created'));
            hideCreateUserForm();
            await loadUsers();
        } else {
            const error = await response.json();
            alert(`${t('common.error')}: ${error.detail}`);
        }
    } catch (error) {
        alert(t('common.error'));
    }
}

function setAdminUserEditorStatus(ok, message) {
    const statusEl = document.getElementById('admin-user-editor-status');
    if (!statusEl) return;
    statusEl.innerHTML = `<div style="padding:8px 10px; border-radius:6px; ${ok ? 'background:#d4edda;color:#155724;' : 'background:#f8d7da;color:#721c24;'}">${message}</div>`;
}

function resetSelectedUserPassword() {
    const passwordInput = document.getElementById('admin-edit-password');
    if (passwordInput) passwordInput.value = '';
}

async function saveSelectedUserProfile() {
    if (!selectedAdminUserId) return;
    const payload = {
        email: (document.getElementById('admin-edit-email')?.value || '').trim(),
        username: (document.getElementById('admin-edit-username')?.value || '').trim(),
        company_name: (document.getElementById('admin-edit-company')?.value || '').trim() || null,
        is_active: !!document.getElementById('admin-edit-active')?.checked,
        is_admin: !!document.getElementById('admin-edit-is-admin')?.checked,
        trial_unlocked: !!document.getElementById('admin-edit-trial-unlocked')?.checked,
        preferred_language: (document.getElementById('admin-edit-lang')?.value || 'en')
    };
    const password = (document.getElementById('admin-edit-password')?.value || '').trim();
    if (password) {
        payload.password = password;
    }
    try {
        const response = await fetch(`/api/admin/users/${selectedAdminUserId}`, {
            method: 'PUT',
            headers: {'Content-Type': 'application/json', 'Authorization': `Bearer ${authToken}`},
            body: JSON.stringify(payload)
        });
        const result = await response.json().catch(() => ({}));
        if (!response.ok) {
            setAdminUserEditorStatus(false, mapApiError(result.detail || t('common.error')));
            return;
        }
        setAdminUserEditorStatus(true, 'Пользователь обновлен');
        await loadUsers();
        await renderUserEditor();
    } catch (error) {
        setAdminUserEditorStatus(false, t('common.error'));
    }
}

async function saveAdminSubscriptionRow(subscriptionId) {
    if (!selectedAdminUserId) return;
    const time = (document.getElementById(`admin-sub-time-${subscriptionId}`)?.value || '').trim();
    if (time && !/^\d{2}:\d{2}$/.test(time)) {
        setAdminUserEditorStatus(false, 'Время должно быть в формате HH:MM');
        return;
    }
    const payload = {
        name: (document.getElementById(`admin-sub-name-${subscriptionId}`)?.value || '').trim(),
        delivery_time: time || '12:00',
        delivery_timezone: (document.getElementById(`admin-sub-tz-${subscriptionId}`)?.value || '').trim() || 'UTC',
        notification_email: (document.getElementById(`admin-sub-email-${subscriptionId}`)?.value || '').trim() || null,
        telegram_username: (document.getElementById(`admin-sub-tg-${subscriptionId}`)?.value || '').trim() || null,
        is_active: !!document.getElementById(`admin-sub-active-${subscriptionId}`)?.checked,
        notify_email: !!document.getElementById(`admin-sub-ne-${subscriptionId}`)?.checked,
        notify_telegram: !!document.getElementById(`admin-sub-nt-${subscriptionId}`)?.checked
    };
    try {
        const response = await fetch(`/api/admin/users/${selectedAdminUserId}/subscriptions/${subscriptionId}`, {
            method: 'PUT',
            headers: {'Content-Type': 'application/json', 'Authorization': `Bearer ${authToken}`},
            body: JSON.stringify(payload)
        });
        const result = await response.json().catch(() => ({}));
        if (!response.ok) {
            setAdminUserEditorStatus(false, mapApiError(result.detail || t('common.error')));
            return;
        }
        setAdminUserEditorStatus(true, `Подписка #${subscriptionId} обновлена`);
        await loadUsers();
        await renderUserEditor();
    } catch (error) {
        setAdminUserEditorStatus(false, t('common.error'));
    }
}

async function triggerAdminSubscriptionSend(subscriptionId) {
    if (!selectedAdminUserId) return;
    setAdminUserEditorStatus(true, `Отправка теста по подписке #${subscriptionId}...`);
    try {
        const response = await fetch('/api/admin/test-subscription-export', {
            method: 'POST',
            headers: {'Content-Type': 'application/json', 'Authorization': `Bearer ${authToken}`},
            body: JSON.stringify({username: adminUsersCache.find(u => u.id === selectedAdminUserId)?.username, subscription_id: subscriptionId})
        });
        const result = await response.json().catch(() => ({}));
        if (!response.ok) {
            setAdminUserEditorStatus(false, mapApiError(result.detail || t('common.error')));
            return;
        }
        setAdminUserEditorStatus(true, `Тест отправлен: ${result.subscription_name} (#${result.subscription_id})`);
    } catch (error) {
        setAdminUserEditorStatus(false, t('common.error'));
    }
}

async function deleteAdminSubscription(subscriptionId) {
    if (!selectedAdminUserId) return;
    if (!confirm(`Удалить подписку #${subscriptionId}?`)) return;
    try {
        const response = await fetch(`/api/admin/users/${selectedAdminUserId}/subscriptions/${subscriptionId}`, {
            method: 'DELETE',
            headers: {'Authorization': `Bearer ${authToken}`}
        });
        const result = await response.json().catch(() => ({}));
        if (!response.ok) {
            setAdminUserEditorStatus(false, mapApiError(result.detail || t('common.error')));
            return;
        }
        setAdminUserEditorStatus(true, `Подписка #${subscriptionId} удалена`);
        await loadUsers();
        await renderUserEditor();
    } catch (error) {
        setAdminUserEditorStatus(false, t('common.error'));
    }
}

async function deleteUser(userId) {
    if (!confirm(t('msg.confirm.delete.user'))) {
        return;
    }

    try {
        const response = await fetch(`/api/admin/users/${userId}`, {
            method: 'DELETE',
            headers: {'Authorization': `Bearer ${authToken}`}
        });

        if (response.ok) {
            alert(t('msg.user.deleted'));
            await loadUsers();
        } else {
            const error = await response.json();
            alert(`${t('common.error')}: ${error.detail}`);
        }
    } catch (error) {
        alert(t('common.error'));
    }
}

// Email Settings Functions
async function loadEmailSettings() {
    try {
        const response = await fetch('/api/admin/email-settings', {
            headers: {'Authorization': `Bearer ${authToken}`}
        });

        if (response.ok) {
            const data = await response.json();
            const statusDiv = document.getElementById('email-settings-status');

            if (data.configured) {
                const settings = data.settings;
                statusDiv.innerHTML = `
                    <div style="background: #d4edda; color: #155724; padding: 10px; border-radius: 5px; border: 1px solid #c3e6cb;">
                        <strong>${t('admin.email.configured')}</strong><br>
                        <small>SMTP: ${settings.smtp_server}:${settings.smtp_port} | ${t('admin.email.from')}: ${settings.from_email}</small>
                    </div>
                `;
            } else {
                statusDiv.innerHTML = `
                    <div style="background: #fff3cd; color: #856404; padding: 10px; border-radius: 5px; border: 1px solid #ffc107;">
                        <strong>${t('admin.email.not.configured')}</strong><br>
                        <small>${t('admin.email.no.notifications')}</small>
                    </div>
                `;
            }
        }
    } catch (error) {
        console.error('Failed to load email settings:', error);
    }
}

function showEmailSettingsForm() {
    document.getElementById('email-settings-form').style.display = 'block';
    document.getElementById('btn-show-email-form').style.display = 'none';
}

function hideEmailSettingsForm() {
    document.getElementById('email-settings-form').style.display = 'none';
    document.getElementById('btn-show-email-form').style.display = 'block';
}

function showSection(name) {
    const sections = {
        search: document.getElementById('search-section'),
        subscriptions: document.getElementById('subscriptions-section'),
        admin: document.getElementById('admin-section')
    };
    Object.values(sections).forEach(s => s && (s.style.display = 'none'));
    if (name === 'subscriptions') {
        sections.subscriptions && (sections.subscriptions.style.display = 'block');
        loadSubscriptions?.();
    } else if (name === 'admin') {
        sections.admin && (sections.admin.style.display = 'block');
    } else {
        sections.search && (sections.search.style.display = 'block');
    }
}

function setActiveMainNav(name) {
    const nav = document.getElementById('main-nav');
    if (!nav) return;
    nav.querySelectorAll('a.nav-link').forEach((a) => a.classList.remove('active'));
    let selector = '';
    if (name === 'search') selector = 'a[href="/"]';
    else if (name === 'subscriptions') selector = 'a[href="/#subscriptions"], a[href="/subscriptions"]';
    else if (name === 'admin') selector = 'a[href="/admin"]';
    if (selector) {
        const target = nav.querySelector(selector);
        if (target) target.classList.add('active');
    }
}

// User settings API (global preferences)
async function loadUserSettings() {
    try {
        const r = await fetch('/api/user-settings/', {headers:{'Authorization': `Bearer ${authToken}`}});
        if (!r.ok) return;
        const s = await r.json();
        const tzGuess = Intl.DateTimeFormat().resolvedOptions().timeZone;
        const el = (id) => document.getElementById(id);
        if (el('pref-notify-email')) el('pref-notify-email').checked = !!s.notify_email;
        if (el('pref-email')) el('pref-email').value = s.notification_email || '';
        if (el('pref-notify-telegram')) el('pref-notify-telegram').checked = !!s.notify_telegram;
        if (el('pref-telegram')) el('pref-telegram').value = s.telegram_username || '';
        if (el('pref-time')) el('pref-time').value = s.delivery_time || '';
        if (el('pref-tz')) el('pref-tz').value = s.delivery_timezone || tzGuess || 'UTC';
        if (el('pref-attach-excel')) el('pref-attach-excel').checked = s.attach_excel_email !== false;
        if (el('pref-attach-pdf')) el('pref-attach-pdf').checked = s.attach_pdf_email !== false;
    } catch (e) {
        console.error('loadUserSettings error', e);
    }
}

async function saveUserSettings() {
    try {
        const el = (id) => document.getElementById(id);
        const payload = {
            notify_email: !!el('pref-notify-email')?.checked,
            notification_email: el('pref-email')?.value || null,
            notify_telegram: !!el('pref-notify-telegram')?.checked,
            telegram_username: el('pref-telegram')?.value || null,
            delivery_time: el('pref-time')?.value || null,
            delivery_timezone: el('pref-tz')?.value || null,
            attach_excel_email: !!el('pref-attach-excel')?.checked,
            attach_pdf_email: !!el('pref-attach-pdf')?.checked
        };
        const r = await fetch('/api/user-settings/', {
            method: 'PUT',
            headers: {'Content-Type':'application/json','Authorization': `Bearer ${authToken}`},
            body: JSON.stringify(payload)
        });
        if (r.ok) {
            const status = document.getElementById('settings-status');
            if (status) status.textContent = t('common.success');
        } else {
            const err = await r.json().catch(()=>({detail:'Error'}));
            const status = document.getElementById('settings-status');
            if (status) status.textContent = `${t('common.error')}: ${err.detail || r.status}`;
        }
    } catch (e) {
        const status = document.getElementById('settings-status');
        if (status) status.textContent = t('common.error');
    }
}

async function saveEmailSettings(event) {
    event.preventDefault();

    const data = {
        smtp_server: document.getElementById('smtp-server').value,
        smtp_port: parseInt(document.getElementById('smtp-port').value),
        smtp_username: document.getElementById('smtp-username').value,
        smtp_password: document.getElementById('smtp-password').value,
        from_email: document.getElementById('from-email').value,
        from_name: document.getElementById('from-name').value || null
    };

    try {
        const response = await fetch('/api/admin/email-settings', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${authToken}`
            },
            body: JSON.stringify(data)
        });

        if (response.ok) {
            alert(t('admin.email.saved'));
            hideEmailSettingsForm();
            await loadEmailSettings();
        } else {
            const error = await response.json();
            alert(`${t('common.error')}: ${error.detail}`);
        }
    } catch (error) {
        alert(t('common.error'));
    }
}

// Sort search results by publication date
function sortResults() {
    if (!allSearchResults || allSearchResults.length === 0) {
        return;
    }

    const sortOrder = document.getElementById('sort-order').value;

    // Sort results by publication date
    allSearchResults.sort((a, b) => {
        const dateA = new Date(a.publication_date || '1970-01-01');
        const dateB = new Date(b.publication_date || '1970-01-01');

        if (sortOrder === 'newest') {
            return dateB - dateA; // Newest first
        } else {
            return dateA - dateB; // Oldest first
        }
    });

    // Re-render results with current sort order
    const result = {
        results: allSearchResults,
        total: allSearchResults.length,
        page: currentPage,
        total_pages: Math.ceil(allSearchResults.length / 100)
    };

    renderSearchResults(result, false);
}
