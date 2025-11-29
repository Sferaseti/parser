// TED Tender Monitor - Frontend JavaScript

let authToken = localStorage.getItem('token');
let currentUser = null;

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    if (authToken) {
        verifyToken();
    }

    // Toggle telegram chat ID field
    document.getElementById('sub-notify-telegram')?.addEventListener('change', (e) => {
        document.getElementById('telegram-chat-group').style.display = e.target.checked ? 'block' : 'none';
    });
});

// Auth Functions
function showTab(tab) {
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    event.target.classList.add('active');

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
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({email, username, password})
        });

        if (response.ok) {
            alert('Registration successful! Please login.');
            showTab('login');
        } else {
            const error = await response.json();
            document.getElementById('register-error').textContent = error.detail;
        }
    } catch (error) {
        document.getElementById('register-error').textContent = 'Registration failed';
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
            body: formData
        });

        if (response.ok) {
            const data = await response.json();
            authToken = data.access_token;
            localStorage.setItem('token', authToken);
            await loadApp();
        } else {
            const error = await response.json();
            document.getElementById('login-error').textContent = error.detail;
        }
    } catch (error) {
        document.getElementById('login-error').textContent = 'Login failed';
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
            document.getElementById('auth-section').style.display = 'none';
            document.getElementById('app-section').style.display = 'block';
            await loadSubscriptions();
        }
    } catch (error) {
        console.error('Failed to load app:', error);
    }
}

function logout() {
    authToken = null;
    currentUser = null;
    localStorage.removeItem('token');
    document.getElementById('auth-section').style.display = 'block';
    document.getElementById('app-section').style.display = 'none';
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
            renderSubscriptions(subscriptions);
        }
    } catch (error) {
        console.error('Failed to load subscriptions:', error);
    }
}

function renderSubscriptions(subscriptions) {
    const container = document.getElementById('subscriptions-list');

    if (subscriptions.length === 0) {
        container.innerHTML = '<p>No subscriptions yet. Create one to start monitoring!</p>';
        return;
    }

    container.innerHTML = subscriptions.map(sub => `
        <div class="subscription-card">
            <h3>
                ${sub.name}
                <span class="status-badge ${sub.is_active ? 'status-active' : 'status-inactive'}">
                    ${sub.is_active ? 'Active' : 'Inactive'}
                </span>
            </h3>
            <div class="filters">
                ${sub.countries.length > 0 ? `
                    <div class="filter-item">
                        <span class="filter-label">Countries:</span>
                        <span class="filter-value">${sub.countries.join(', ')}</span>
                    </div>
                ` : ''}
                ${sub.cpv_codes.length > 0 ? `
                    <div class="filter-item">
                        <span class="filter-label">CPV Codes:</span>
                        <span class="filter-value">${sub.cpv_codes.join(', ')}</span>
                    </div>
                ` : ''}
                ${sub.keywords.length > 0 ? `
                    <div class="filter-item">
                        <span class="filter-label">Keywords:</span>
                        <span class="filter-value">${sub.keywords.join(', ')}</span>
                    </div>
                ` : ''}
                ${sub.min_value || sub.max_value ? `
                    <div class="filter-item">
                        <span class="filter-label">Value Range:</span>
                        <span class="filter-value">
                            ${sub.min_value ? `€${sub.min_value.toLocaleString()}` : '€0'} -
                            ${sub.max_value ? `€${sub.max_value.toLocaleString()}` : '∞'}
                        </span>
                    </div>
                ` : ''}
                <div class="filter-item">
                    <span class="filter-label">Notifications:</span>
                    <span class="filter-value">
                        ${sub.notify_email ? '📧 Email' : ''}
                        ${sub.notify_telegram ? '📱 Telegram' : ''}
                    </span>
                </div>
            </div>
            <div class="subscription-actions">
                <button class="btn-toggle" onclick="toggleSubscription(${sub.id}, ${!sub.is_active})">
                    ${sub.is_active ? 'Pause' : 'Activate'}
                </button>
                <button class="btn-delete" onclick="deleteSubscription(${sub.id})">Delete</button>
            </div>
        </div>
    `).join('');
}

async function createSubscription(event) {
    event.preventDefault();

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
        telegram_chat_id: document.getElementById('sub-telegram-chat').value || null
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
            alert('Subscription created successfully!');
            hideAddSubscription();
            await loadSubscriptions();
        } else {
            const error = await response.json();
            alert(`Error: ${error.detail}`);
        }
    } catch (error) {
        alert('Failed to create subscription');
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
        alert('Failed to update subscription');
    }
}

async function deleteSubscription(id) {
    if (!confirm('Are you sure you want to delete this subscription?')) {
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
        alert('Failed to delete subscription');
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

    // Clear text inputs
    document.getElementById('search-keywords').value = '';
    document.getElementById('search-exclude-keywords').value = '';
    document.getElementById('search-min-value').value = '';
    document.getElementById('search-max-value').value = '';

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

    const resultsContainer = document.getElementById('search-results');
    resultsContainer.innerHTML = '<p>🔍 Поиск тендеров...</p>';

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
        // Use the first selected range
        const range = valueRanges[0].split('-');
        if (!min_value) min_value = parseInt(range[0]);
        if (!max_value) max_value = parseInt(range[1]);
    }

    const data = {
        countries: countries,
        cpv_codes: cpv_codes,
        keywords: keywords,
        exclude_keywords: exclude_keywords,
        min_value: min_value,
        max_value: max_value,
        limit: 20
    };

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

            // Show loading message
            resultsContainer.innerHTML = '<p>📝 Перевод результатов на русский язык...</p>';

            // Translate results
            await translateAndRenderResults(result);
        } else {
            const error = await response.json();
            resultsContainer.innerHTML = `<p class="error">Ошибка поиска: ${error.detail}</p>`;
        }
    } catch (error) {
        resultsContainer.innerHTML = '<p class="error">Ошибка поиска. Попробуйте еще раз.</p>';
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
        resultsContainer.innerHTML = `<p>📝 Перевод тендера ${i + 1} из ${result.results.length}...</p>`;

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

function renderSearchResults(result) {
    const container = document.getElementById('search-results');

    if (!result.results || result.results.length === 0) {
        container.innerHTML = '<p>Тендеры не найдены по заданным критериям.</p>';
        return;
    }

    const html = `
        <h3>${result.message}</h3>
        <div class="tender-results">
            ${result.results.map(tender => `
                <div class="tender-card">
                    <h4>${tender.title_ru || tender.title}</h4>
                    ${tender.title_ru && tender.title !== tender.title_ru ? `
                        <p style="margin: 5px 0; color: #888; font-size: 0.9em; font-style: italic;">Оригинал: ${tender.title}</p>
                    ` : ''}

                    ${tender.description && tender.description !== tender.title ? `
                        <div style="margin: 15px 0; padding: 15px; background: #f8f9fa; border-left: 4px solid #667eea; border-radius: 4px;">
                            <strong style="color: #667eea;">Описание тендера:</strong>
                            <p style="margin: 8px 0 0 0; color: #333; line-height: 1.6;">${tender.description_ru || tender.description}</p>
                            ${tender.description_ru && tender.description !== tender.description_ru ? `
                                <details style="margin-top: 10px;">
                                    <summary style="cursor: pointer; color: #888; font-size: 0.85em;">Показать оригинал</summary>
                                    <p style="margin: 5px 0; color: #888; font-size: 0.9em; font-style: italic;">${tender.description}</p>
                                </details>
                            ` : ''}
                        </div>
                    ` : ''}

                    <div class="tender-details">
                        <div class="tender-detail-item">
                            <span class="detail-label">ID извещения:</span>
                            <span class="detail-value">${tender.notice_id}</span>
                        </div>

                        ${tender.contract_nature ? `
                            <div class="tender-detail-item">
                                <span class="detail-label">Тип контракта:</span>
                                <span class="detail-value">${tender.contract_nature_ru || tender.contract_nature}</span>
                            </div>
                        ` : ''}

                        <div style="margin-top: 15px; padding-top: 15px; border-top: 2px solid #e0e0e0;">
                            <h5 style="margin: 0 0 10px 0; color: #667eea;">📋 Информация о заказчике</h5>

                            <div class="tender-detail-item">
                                <span class="detail-label">Название:</span>
                                <span class="detail-value">${tender.buyer_name_ru || tender.buyer_name || 'Не указано'}</span>
                            </div>

                            ${tender.buyer_city && tender.buyer_city !== 'N/A' ? `
                                <div class="tender-detail-item">
                                    <span class="detail-label">Город:</span>
                                    <span class="detail-value">${tender.buyer_city}</span>
                                </div>
                            ` : ''}

                            ${tender.buyer_contact_person ? `
                                <div class="tender-detail-item">
                                    <span class="detail-label">Контактное лицо:</span>
                                    <span class="detail-value">${tender.buyer_contact_person}</span>
                                </div>
                            ` : ''}

                            ${tender.buyer_email ? `
                                <div class="tender-detail-item">
                                    <span class="detail-label">Email:</span>
                                    <span class="detail-value"><a href="mailto:${tender.buyer_email}" style="color: #667eea;">${tender.buyer_email}</a></span>
                                </div>
                            ` : ''}

                            ${tender.buyer_phone ? `
                                <div class="tender-detail-item">
                                    <span class="detail-label">Телефон:</span>
                                    <span class="detail-value"><a href="tel:${tender.buyer_phone}" style="color: #667eea;">${tender.buyer_phone}</a></span>
                                </div>
                            ` : ''}

                            ${tender.buyer_website ? `
                                <div class="tender-detail-item">
                                    <span class="detail-label">Веб-сайт:</span>
                                    <span class="detail-value"><a href="${tender.buyer_website}" target="_blank" style="color: #667eea;">${tender.buyer_website}</a></span>
                                </div>
                            ` : ''}
                        </div>

                        ${tender.country ? `
                            <div class="tender-detail-item">
                                <span class="detail-label">Место исполнения:</span>
                                <span class="detail-value">${tender.country}</span>
                            </div>
                        ` : ''}

                        <div class="tender-detail-item">
                            <span class="detail-label">Дата публикации:</span>
                            <span class="detail-value">${tender.publication_date || 'Не указана'}</span>
                        </div>

                        ${tender.deadline ? `
                            <div class="tender-detail-item">
                                <span class="detail-label">Срок подачи:</span>
                                <span class="detail-value" style="font-weight: 600; color: #e74c3c;">${tender.deadline}</span>
                            </div>
                        ` : ''}

                        ${tender.value ? `
                            <div class="tender-detail-item">
                                <span class="detail-label">Ориентировочная стоимость:</span>
                                <span class="detail-value" style="font-weight: 600; color: #2ecc71; font-size: 1.1em;">${tender.currency} ${tender.value.toLocaleString()}</span>
                            </div>
                        ` : ''}

                        ${tender.cpv_codes && tender.cpv_codes.length > 0 ? `
                            <div class="tender-detail-item">
                                <span class="detail-label">Коды CPV:</span>
                                <span class="detail-value">${tender.cpv_codes.join(', ')}</span>
                            </div>
                        ` : ''}

                        ${tender.documents && tender.documents.length > 0 ? `
                            <div class="tender-detail-item">
                                <span class="detail-label">Документы:</span>
                                <span class="detail-value">${tender.documents.length} документ(ов) доступно</span>
                            </div>
                        ` : ''}
                    </div>

                    <div class="tender-actions">
                        ${tender.url ? `
                            <a href="${tender.url}" target="_blank" class="btn-secondary">Открыть на TED</a>
                        ` : ''}
                        ${tender.documents && tender.documents.length > 0 ? `
                            ${tender.documents.slice(0, 3).map((doc, idx) => `
                                <a href="${doc}" target="_blank" class="btn-secondary">Документ ${idx + 1}</a>
                            `).join('')}
                        ` : ''}
                    </div>
                </div>
            `).join('')}
        </div>
    `;

    container.innerHTML = html;
}
