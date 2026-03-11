document.addEventListener('DOMContentLoaded', () => {
    // Pre-fill publication date range with last 30 days if empty
    try {
        const fromEl = document.getElementById('search-date-from');
        const toEl = document.getElementById('search-date-to');
        if (fromEl && toEl) {
            const today = new Date();
            const monthAgo = new Date(today);
            monthAgo.setDate(today.getDate() - 30);
            const todayStr = today.toISOString().split('T')[0];
            const monthAgoStr = monthAgo.toISOString().split('T')[0];
            if (!fromEl.value) fromEl.value = monthAgoStr;
            if (!toEl.value) toEl.value = todayStr;
        }
        // Reflect selection in date-range radios (choose "month" if exists)
        const monthRadio = Array.from(document.querySelectorAll('input[name=\"date-range\"]'))
            .find(rb => rb.value === 'month');
        if (monthRadio) {
            monthRadio.checked = true;
        }
    } catch (e) {}
    if (typeof window.searchTenders === 'function') {
        window.searchTenders = async function(event) {
            event.preventDefault();
            currentPage = 1;
            allSearchResults = [];
            const resultsContainer = document.getElementById('search-results');
            resultsContainer.innerHTML = `<p>${t('search.loading')}</p>`;
            const countries = getCheckedValues('country');
            const cpv_codes = getCheckedValues('cpv');
            const keywords = parseCommaList(document.getElementById('search-keywords').value);
            const exclude_keywords = parseCommaList(document.getElementById('search-exclude-keywords').value);
            let min_value = parseInt(document.getElementById('search-min-value').value) || null;
            let max_value = parseInt(document.getElementById('search-max-value').value) || null;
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
            // Default to last 30 days if no date selected
            if (!date_from && !date_to) {
                const today = new Date();
                const monthAgo = new Date(today);
                monthAgo.setDate(today.getDate() - 30);
                date_from = monthAgo.toISOString().split('T')[0];
                date_to = today.toISOString().split('T')[0];
            }
            let deadline_from = document.getElementById('search-deadline-from').value || null;
            let deadline_to = document.getElementById('search-deadline-to').value || null;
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
            let procurement_level = null;
            const levelRadios = Array.from(document.querySelectorAll('input[name="procurement-level"]'));
            const levelSelected = levelRadios.find(rb => rb.checked && rb.value !== '');
            if (levelSelected) {
                procurement_level = levelSelected.value;
            }
            const participation_format = getCheckedValues('participation-format');
            const doc_languages = getCheckedValues('doc-lang');
            const nature_of_contract = getCheckedValues('nature');
            const data = {
                countries,
                cpv_codes,
                keywords,
                exclude_keywords,
                min_value,
                max_value,
                date_from,
                date_to,
                deadline_from,
                deadline_to,
                procurement_level,
                participation_format,
                doc_languages,
                nature_of_contract,
                page: 1,
                limit: 100
            };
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
                        result.total = result.results.length;
                        result.message = `Found ${result.results.length} tenders matching your criteria`;
                    }
                    allSearchResults = result.results || [];
                    allSearchResults.sort((a, b) => {
                        const dateA = new Date(a.publication_date || '1970-01-01');
                        const dateB = new Date(b.publication_date || '1970-01-01');
                        return dateB - dateA;
                    });
                    result.results = allSearchResults;
                    const currentPageInfo = result.page || 1;
                    const totalPages = result.total_pages || 1;
                    const hasMore = currentPageInfo < totalPages;
                    renderSearchResults(result, hasMore);
                } else {
                    const error = await response.json();
                    resultsContainer.innerHTML = `<p class=\"error\">${t('common.error')}: ${error.detail}</p>`;
                }
            } catch (error) {
                resultsContainer.innerHTML = `<p class=\"error\">${t('common.error')}</p>`;
            }
        };
    }
});
