// TED Tender Monitor - Frontend JavaScript

let authToken = localStorage.getItem('token');
let currentUser = null;

// Search pagination
let currentSearchParams = null;
let currentPage = 1;
let allSearchResults = [];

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
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({email, username, password})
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
            successMsg.innerHTML = '✅ Регистрация успешна! Теперь войдите в систему.';
            loginForm.insertBefore(successMsg, loginForm.firstChild);

            // Remove success message after 5 seconds
            setTimeout(() => successMsg.remove(), 5000);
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

            // Show admin badge if user is admin
            if (currentUser.is_admin) {
                document.getElementById('user-email').innerHTML = `${currentUser.email} <span style="background: #e74c3c; color: white; padding: 2px 8px; border-radius: 3px; font-size: 0.8em; margin-left: 5px;">👑 ADMIN</span>`;
            }

            // Show/hide sections based on user role
            const adminSection = document.getElementById('admin-section');
            const searchSection = document.getElementById('search-section');
            const subscriptionsSection = document.getElementById('subscriptions-section');

            if (currentUser.is_admin) {
                // Admin: show admin panel, hide search
                if (adminSection) adminSection.style.display = 'block';
                if (searchSection) searchSection.style.display = 'none';

                await loadAdminStats();
                await loadEmailSettings();
                await loadUsers();
            } else {
                // Regular user: hide admin panel, show search
                if (adminSection) adminSection.style.display = 'none';
                if (searchSection) searchSection.style.display = 'block';

                // Load subscriptions only if on subscriptions page
                if (subscriptionsSection) {
                    await loadSubscriptions();
                }
            }

            document.getElementById('auth-section').style.display = 'none';
            document.getElementById('app-section').style.display = 'block';
        }
    } catch (error) {
        console.error('Failed to load app:', error);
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
                ${sub.exclude_keywords && sub.exclude_keywords.length > 0 ? `
                    <div class="filter-item">
                        <span class="filter-label">Exclude Keywords:</span>
                        <span class="filter-value">${sub.exclude_keywords.join(', ')}</span>
                    </div>
                ` : ''}
                ${sub.date_from || sub.date_to ? `
                    <div class="filter-item">
                        <span class="filter-label">Date Range:</span>
                        <span class="filter-value">
                            ${sub.date_from || 'Any'} - ${sub.date_to || 'Any'}
                        </span>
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

            // Render results - show "Load More" if we got exactly 100 results (might be more)
            const hasMore = result.results.length === 100;
            renderSearchResults(result, hasMore);
        } else {
            const error = await response.json();
            resultsContainer.innerHTML = `<p class="error">Ошибка поиска: ${error.detail}</p>`;
        }
    } catch (error) {
        resultsContainer.innerHTML = '<p class="error">Ошибка поиска. Попробуйте еще раз.</p>';
    }
}

async function loadMoreTenders() {
    if (!currentSearchParams) {
        alert('Сначала выполните поиск');
        return;
    }

    // Increment page
    currentPage++;

    const loadMoreBtn = document.getElementById('load-more-btn');
    if (loadMoreBtn) {
        loadMoreBtn.disabled = true;
        loadMoreBtn.textContent = '⏳ Загрузка...';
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
                // If got less than 100, means no more results
                const hasMore = result.results.length === 100;
                renderSearchResults({ results: allSearchResults, message: `Найдено ${allSearchResults.length} тендеров` }, hasMore);
            } else {
                // No more results
                if (loadMoreBtn) {
                    loadMoreBtn.textContent = 'Больше результатов нет';
                    loadMoreBtn.disabled = true;
                }
            }
        } else {
            alert('Ошибка загрузки следующей страницы');
            if (loadMoreBtn) {
                loadMoreBtn.disabled = false;
                loadMoreBtn.textContent = '📥 Загрузить еще';
            }
        }
    } catch (error) {
        console.error('Error loading more:', error);
        alert('Ошибка загрузки');
        if (loadMoreBtn) {
            loadMoreBtn.disabled = false;
            loadMoreBtn.textContent = '📥 Загрузить еще';
        }
    }
}

async function saveAsSubscription() {
    // Prompt user for subscription name
    const subscriptionName = prompt('Enter a name for this subscription:');

    if (!subscriptionName || subscriptionName.trim() === '') {
        alert('Subscription name is required');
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
        const range = valueRanges[0].split('-');
        if (!min_value) min_value = parseInt(range[0]);
        if (!max_value) max_value = parseInt(range[1]);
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
        telegram_chat_id: null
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
            // Show success message
            alert('Подписка успешно создана!');
            // Refresh subscriptions list
            await loadSubscriptions();
        } else {
            // Clone response to read body twice if needed
            const clone = response.clone();
            let errorMessage = `Ошибка ${response.status}: `;
            try {
                const error = await response.json();
                errorMessage += error.detail || JSON.stringify(error);
            } catch (e) {
                try {
                    errorMessage += await clone.text();
                } catch (e2) {
                    errorMessage += 'Не удалось прочитать ответ сервера';
                }
            }
            // Show error message
            alert(errorMessage);
            console.error('Subscription error:', errorMessage);
        }
    } catch (error) {
        // Show error message
        alert('Ошибка сети при создании подписки: ' + error.message);
        console.error('Network error:', error);
    }
}

async function exportToExcel(event) {
    // Get button element
    const button = event ? event.target : null;
    const originalText = button ? button.textContent : '📊 Выгрузить все в Excel';

    // Show loading indicator
    if (button) {
        button.disabled = true;
        button.textContent = '⏳ Формирование Excel...';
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

            alert('✅ Excel файл успешно сформирован и загружен!');
        } else {
            const error = await response.json();
            alert(`❌ Ошибка при формировании Excel: ${error.detail}`);
            console.error('Excel export error:', error);
        }
    } catch (error) {
        alert('❌ Ошибка сети при формировании Excel: ' + error.message);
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

    if (!result.results || result.results.length === 0) {
        container.innerHTML = '<p>Тендеры не найдены по заданным критериям.</p>';
        return;
    }

    // Calculate result info
    const showingCount = result.results.length;
    const totalInfo = hasMore ? `${showingCount}+ (есть еще)` : `${showingCount}`;

    const html = `
        <div style="background: #e3f2fd; padding: 15px; border-radius: 8px; margin-bottom: 20px; border-left: 4px solid #2196f3;">
            <h3 style="margin: 0 0 5px 0; color: #1976d2;">📊 Результаты поиска</h3>
            <p style="margin: 0; font-size: 16px;">
                <strong>Показано тендеров:</strong> ${totalInfo}
                ${hasMore ? '<br><small style="color: #666;">💡 Нажмите "Загрузить еще" для просмотра следующих результатов</small>' : ''}
            </p>
        </div>
        <div class="tender-results">
            ${result.results.map(tender => `
                <div class="tender-card">
                    <h4>${tender.title || 'No title'}</h4>

                    <div class="tender-details">
                        <div class="tender-detail-item">
                            <span class="detail-label">ID извещения:</span>
                            <span class="detail-value"><strong>${tender.notice_id}</strong></span>
                        </div>

                        ${tender.form_type && tender.form_type !== 'N/A' ? `
                            <div class="tender-detail-item">
                                <span class="detail-label">Тип:</span>
                                <span class="detail-value">${tender.form_type === 'competition' ? '📢 Конкурс' : tender.form_type === 'result' ? '✅ Результат' : tender.form_type}</span>
                            </div>
                        ` : ''}

                        <div class="tender-detail-item">
                            <span class="detail-label">Дата публикации:</span>
                            <span class="detail-value"><strong style="color: #667eea;">${tender.publication_date || 'Не указана'}</strong></span>
                        </div>

                        ${tender.deadline ? `
                            <div class="tender-detail-item">
                                <span class="detail-label">⏰ Дедлайн подачи:</span>
                                <span class="detail-value"><strong style="color: #e74c3c;">${tender.deadline}</strong></span>
                            </div>
                        ` : ''}

                        ${tender.estimated_value && tender.currency ? `
                            <div class="tender-detail-item">
                                <span class="detail-label">💰 Бюджет:</span>
                                <span class="detail-value"><strong style="color: #27ae60;">${formatBudget(tender.estimated_value, tender.currency)}</strong></span>
                            </div>
                        ` : ''}

                        <div style="margin-top: 15px; padding-top: 15px; border-top: 2px solid #e0e0e0;">
                            <h5 style="margin: 0 0 10px 0; color: #667eea;">📋 Информация о заказчике</h5>

                            <div class="tender-detail-item">
                                <span class="detail-label">Название:</span>
                                <span class="detail-value">${tender.buyer_name || 'Не указано'}</span>
                            </div>

                            ${tender.buyer_country ? `
                                <div class="tender-detail-item">
                                    <span class="detail-label">Страна заказчика:</span>
                                    <span class="detail-value">🌍 ${getCountryName(tender.buyer_country)}</span>
                                </div>
                            ` : ''}

                            ${tender.performance_country && tender.performance_country !== tender.buyer_country ? `
                                <div class="tender-detail-item">
                                    <span class="detail-label">Страна выполнения:</span>
                                    <span class="detail-value">📍 ${getCountryName(tender.performance_country)}</span>
                                </div>
                            ` : ''}
                        </div>

                        ${tender.description ? `
                            <div style="margin-top: 15px; padding-top: 15px; border-top: 2px solid #e0e0e0;">
                                <h5 style="margin: 0 0 10px 0; color: #667eea;">📝 Описание</h5>
                                <div style="font-size: 0.9em; color: #555; line-height: 1.5;">
                                    ${tender.description}
                                </div>
                            </div>
                        ` : ''}

                        <div style="margin-top: 10px; padding: 10px; background: #f8f9fa; border-radius: 4px; font-size: 0.9em; color: #666;">
                            💡 <strong>Полная информация:</strong> Нажмите "Открыть на TED" или "Скачать PDF" для просмотра всех деталей тендера (CPV коды, полная стоимость, все требования, критерии оценки и т.д.)
                        </div>
                    </div>

                    <div class="tender-actions" style="display: flex; gap: 10px; flex-wrap: wrap; margin-top: 15px;">
                        ${tender.html_url ? `
                            <a href="${tender.html_url}" target="_blank" class="btn-primary" style="flex: 1; min-width: 200px;">
                                🌐 Открыть на TED
                            </a>
                        ` : ''}
                        ${tender.pdf_url ? `
                            <a href="${tender.pdf_url}" target="_blank" class="btn-secondary" style="flex: 1; min-width: 200px;">
                                📄 Скачать PDF
                            </a>
                        ` : ''}
                        ${tender.all_pdf_links && Object.keys(tender.all_pdf_links).length > 1 ? `
                            <details style="flex: 1; min-width: 200px;">
                                <summary class="btn-secondary" style="cursor: pointer; list-style: none;">
                                    🌍 PDF на других языках (${Object.keys(tender.all_pdf_links).length})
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
                    📥 Загрузить еще 100 результатов
                </button>
            </div>
        ` : ''}
    `;

    container.innerHTML = html;
}

// Admin Functions
async function sendNotificationsToAll() {
    if (!confirm('Отправить email уведомления всем активным подпискам?')) {
        return;
    }

    const resultDiv = document.getElementById('admin-result');
    resultDiv.innerHTML = '<p style="color: #667eea;">📧 Отправка уведомлений...</p>';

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
                    <h4>✅ Уведомления отправлены!</h4>
                    <p><strong>Всего отправлено:</strong> ${result.total_sent}</p>
                    <p><strong>Ошибок:</strong> ${result.total_failed}</p>
                </div>
            `;
        } else {
            const error = await response.json();
            resultDiv.innerHTML = `<p style="color: #e74c3c;">❌ Ошибка: ${error.detail}</p>`;
        }
    } catch (error) {
        resultDiv.innerHTML = `<p style="color: #e74c3c;">❌ Ошибка отправки: ${error.message}</p>`;
    }
}

async function sendTestEmail() {
    const email = prompt('Введите email для тестового письма:', currentUser.email);
    if (!email) return;

    const resultDiv = document.getElementById('admin-result');
    resultDiv.innerHTML = '<p style="color: #667eea;">📧 Отправка тестового письма...</p>';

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
                    <h4>✅ ${result.message}</h4>
                    <p>Отправлено ${result.tender_count} тестовых тендеров</p>
                </div>
            `;
        } else {
            const error = await response.json();
            resultDiv.innerHTML = `<p style="color: #e74c3c;">❌ Ошибка: ${error.detail}</p>`;
        }
    } catch (error) {
        resultDiv.innerHTML = `<p style="color: #e74c3c;">❌ Ошибка отправки: ${error.message}</p>`;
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
                        <p style="margin: 0; opacity: 0.9;">Всего подписок</p>
                    </div>
                    <div style="background: #27ae60; color: white; padding: 15px; border-radius: 8px;">
                        <h3 style="margin: 0 0 5px 0; font-size: 2em;">${stats.active_subscriptions}</h3>
                        <p style="margin: 0; opacity: 0.9;">Активных</p>
                    </div>
                    <div style="background: #3498db; color: white; padding: 15px; border-radius: 8px;">
                        <h3 style="margin: 0 0 5px 0; font-size: 2em;">${stats.email_notifications_enabled}</h3>
                        <p style="margin: 0; opacity: 0.9;">Email уведомления</p>
                    </div>
                    <div style="background: #9b59b6; color: white; padding: 15px; border-radius: 8px;">
                        <h3 style="margin: 0 0 5px 0; font-size: 2em;">${stats.telegram_notifications_enabled}</h3>
                        <p style="margin: 0; opacity: 0.9;">Telegram уведомления</p>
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
            renderUsers(users);
        }
    } catch (error) {
        console.error('Failed to load users:', error);
    }
}

function renderUsers(users) {
    const container = document.getElementById('users-list');

    if (users.length === 0) {
        container.innerHTML = '<p>Нет пользователей</p>';
        return;
    }

    container.innerHTML = `
        <table style="width: 100%; border-collapse: collapse; margin-top: 15px;">
            <thead>
                <tr style="background: #f8f9fa; border-bottom: 2px solid #dee2e6;">
                    <th style="padding: 12px; text-align: left;">Пользователь</th>
                    <th style="padding: 12px; text-align: left;">Email</th>
                    <th style="padding: 12px; text-align: left;">Компания</th>
                    <th style="padding: 12px; text-align: center;">Подписки</th>
                    <th style="padding: 12px; text-align: center;">Роль</th>
                    <th style="padding: 12px; text-align: center;">Статус</th>
                    <th style="padding: 12px; text-align: center;">Действия</th>
                </tr>
            </thead>
            <tbody>
                ${users.map(user => `
                    <tr style="border-bottom: 1px solid #dee2e6;">
                        <td style="padding: 12px;">${user.username}</td>
                        <td style="padding: 12px;">${user.email}</td>
                        <td style="padding: 12px;">${user.company_name || '-'}</td>
                        <td style="padding: 12px; text-align: center;">${user.subscriptions_count}</td>
                        <td style="padding: 12px; text-align: center;">
                            ${user.is_admin ? '<span style="background: #e74c3c; color: white; padding: 2px 8px; border-radius: 3px; font-size: 0.85em;">👑 Admin</span>' : '<span style="background: #95a5a6; color: white; padding: 2px 8px; border-radius: 3px; font-size: 0.85em;">User</span>'}
                        </td>
                        <td style="padding: 12px; text-align: center;">
                            ${user.is_active ? '<span style="color: #27ae60;">✓ Активен</span>' : '<span style="color: #e74c3c;">✗ Неактивен</span>'}
                        </td>
                        <td style="padding: 12px; text-align: center;">
                            <button onclick="editUser(${user.id})" style="background: #3498db; color: white; border: none; padding: 5px 10px; border-radius: 3px; cursor: pointer; margin-right: 5px;">✏️ Изменить</button>
                            <button onclick="deleteUser(${user.id})" style="background: #e74c3c; color: white; border: none; padding: 5px 10px; border-radius: 3px; cursor: pointer;">🗑️ Удалить</button>
                        </td>
                    </tr>
                `).join('')}
            </tbody>
        </table>
    `;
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
            alert('Пользователь создан успешно!');
            hideCreateUserForm();
            await loadUsers();
        } else {
            const error = await response.json();
            alert(`Ошибка: ${error.detail}`);
        }
    } catch (error) {
        alert('Ошибка создания пользователя');
    }
}

async function editUser(userId) {
    // Fetch user data
    const response = await fetch('/api/admin/users', {
        headers: {'Authorization': `Bearer ${authToken}`}
    });

    if (response.ok) {
        const users = await response.json();
        const user = users.find(u => u.id === userId);

        if (user) {
            const newPassword = prompt(`Изменить пользователя: ${user.username}\n\nНовый пароль (оставьте пустым, чтобы не менять):`);
            const isActive = confirm(`Пользователь активен?\nТекущий статус: ${user.is_active ? 'Активен' : 'Неактивен'}`);
            const isAdmin = confirm(`Права администратора?\nТекущие права: ${user.is_admin ? 'Администратор' : 'Пользователь'}`);

            const updateData = {
                is_active: isActive,
                is_admin: isAdmin
            };

            if (newPassword && newPassword.trim() !== '') {
                updateData.password = newPassword;
            }

            try {
                const updateResponse = await fetch(`/api/admin/users/${userId}`, {
                    method: 'PUT',
                    headers: {
                        'Content-Type': 'application/json',
                        'Authorization': `Bearer ${authToken}`
                    },
                    body: JSON.stringify(updateData)
                });

                if (updateResponse.ok) {
                    alert('Пользователь обновлен успешно!');
                    await loadUsers();
                } else {
                    const error = await updateResponse.json();
                    alert(`Ошибка: ${error.detail}`);
                }
            } catch (error) {
                alert('Ошибка обновления пользователя');
            }
        }
    }
}

async function deleteUser(userId) {
    if (!confirm('Вы уверены, что хотите удалить этого пользователя? Это действие необратимо!')) {
        return;
    }

    try {
        const response = await fetch(`/api/admin/users/${userId}`, {
            method: 'DELETE',
            headers: {'Authorization': `Bearer ${authToken}`}
        });

        if (response.ok) {
            alert('Пользователь удален');
            await loadUsers();
        } else {
            const error = await response.json();
            alert(`Ошибка: ${error.detail}`);
        }
    } catch (error) {
        alert('Ошибка удаления пользователя');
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
                        <strong>✓ Почта настроена</strong><br>
                        <small>SMTP: ${settings.smtp_server}:${settings.smtp_port} | От: ${settings.from_email}</small>
                    </div>
                `;
            } else {
                statusDiv.innerHTML = `
                    <div style="background: #fff3cd; color: #856404; padding: 10px; border-radius: 5px; border: 1px solid #ffc107;">
                        <strong>⚠ Почта не настроена</strong><br>
                        <small>Уведомления пользователям не будут отправляться</small>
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
            alert('✓ Настройки почты сохранены успешно!');
            hideEmailSettingsForm();
            await loadEmailSettings();
        } else {
            const error = await response.json();
            alert(`Ошибка: ${error.detail}`);
        }
    } catch (error) {
        alert('Ошибка сохранения настроек');
    }
}
