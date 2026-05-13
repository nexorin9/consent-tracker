const API_BASE = '/api';

// State
let currentFilter = 'all';
let currentPage = 1;
let currentSearch = '';
const pageSize = 10;
let allRecords = [];

// Load stats on page load
document.addEventListener('DOMContentLoaded', () => {
    loadStats();
    loadRecords();
    setupEventListeners();
    setupModal();
});

function setupEventListeners() {
    // New consent button
    document.getElementById('btn-new').addEventListener('click', () => {
        showModal('new-modal');
    });

    // Form submit
    document.getElementById('new-form').addEventListener('submit', (e) => {
        e.preventDefault();
        createConsent();
    });
}

function setupModal() {
    // Close modal on outside click
    document.querySelectorAll('.modal').forEach(modal => {
        modal.addEventListener('click', (e) => {
            if (e.target === modal) hideModals();
        });
    });
}

function hideModals() {
    document.querySelectorAll('.modal').forEach(m => m.classList.remove('active'));
}

// Load statistics
async function loadStats() {
    try {
        const response = await fetch(`${API_BASE}/consents`);
        const data = await response.json();

        const records = data.records || [];

        // Count by status
        const counts = {
            pending: records.filter(r => r.current_state === 'PENDING').length,
            received: records.filter(r => r.current_state === 'NURSE_RECEIVED').length,
            signed: records.filter(r => r.current_state === 'PATIENT_SIGNED').length,
            archived: records.filter(r => r.current_state === 'ARCHIVED').length
        };

        document.getElementById('count-pending').textContent = counts.pending;
        document.getElementById('count-received').textContent = counts.received;
        document.getElementById('count-signed').textContent = counts.signed;
        document.getElementById('count-archived').textContent = counts.archived;

        // Click on stat card to filter
        document.querySelectorAll('.stat-card').forEach(card => {
            card.addEventListener('click', () => {
                const filter = card.dataset.filter;
                setFilter(filter);
            });
        });

    } catch (error) {
        console.error('Failed to load stats:', error);
    }
}

// Load records
async function loadRecords() {
    try {
        const response = await fetch(`${API_BASE}/consents`);
        const data = await response.json();

        allRecords = data.records || [];

        renderRecords();
    } catch (error) {
        console.error('Failed to load records:', error);
    }
}

// Render records table
function renderRecords() {
    const tbody = document.getElementById('records-body');
    let filtered = allRecords;

    // Apply filter
    if (currentFilter !== 'all') {
        const stateMap = {
            'pending': 'PENDING',
            'received': 'NURSE_RECEIVED',
            'signed': 'PATIENT_SIGNED',
            'archived': 'ARCHIVED'
        };
        filtered = allRecords.filter(r => r.current_state === stateMap[currentFilter]);
    }

    // Apply search
    if (currentSearch) {
        const searchLower = currentSearch.toLowerCase();
        filtered = filtered.filter(r => r.patient_name.toLowerCase().includes(searchLower));
    }

    // Pagination
    const totalPages = Math.ceil(filtered.length / pageSize);
    const start = (currentPage - 1) * pageSize;
    const end = start + pageSize;
    const pageRecords = filtered.slice(start, end);

    if (pageRecords.length === 0) {
        tbody.innerHTML = `<tr><td colspan="5" class="loading">暂无数据</td></tr>`;
        return;
    }

    tbody.innerHTML = pageRecords.map(record => `
        <tr>
            <td>${record.record_id}</td>
            <td>${highlightSearch(record.patient_name)}</td>
            <td>${getFormTypeName(record.form_type)}</td>
            <td><span class="status-badge status-${getStatusClass(record.current_state)}">${getStatusName(record.current_state)}</span></td>
            <td>
                <button class="action-btn view" onclick="viewDetail('${record.record_id}')">查看</button>
                ${getNextAction(record)}
            </td>
        </tr>
    `).join('');

    renderPagination(totalPages);
}

function getStatusClass(state) {
    const map = {
        'PENDING': 'pending',
        'NURSE_RECEIVED': 'received',
        'PATIENT_SIGNED': 'signed',
        'ARCHIVED': 'archived'
    };
    return map[state] || 'pending';
}

function getStatusName(state) {
    const map = {
        'PENDING': '待签署',
        'NURSE_RECEIVED': '护士已收',
        'PATIENT_SIGNED': '患者已签',
        'ARCHIVED': '归档完成'
    };
    return map[state] || state;
}

function getFormTypeName(type) {
    const map = {
        'SURGERY': '手术',
        'ANESTHESIA': '麻醉',
        'EXAMINATION': '检查',
        'BLOOD_TRANSFUSION': '输血',
        'OTHER': '其他'
    };
    return map[type] || type;
}

function getNextAction(record) {
    const state = record.current_state;
    if (state === 'PENDING') {
        return `<button class="action-btn next" onclick="nextState('${record.record_id}', 'receive')">护士签收</button>`;
    } else if (state === 'NURSE_RECEIVED') {
        return `<button class="action-btn next" onclick="nextState('${record.record_id}', 'sign')">患者签字</button>`;
    } else if (state === 'PATIENT_SIGNED') {
        return `<button class="action-btn next" onclick="nextState('${record.record_id}', 'archive')">归档</button>`;
    }
    return '';
}

// Pagination
function renderPagination(totalPages) {
    const pagination = document.getElementById('pagination');
    if (totalPages <= 1) {
        pagination.innerHTML = '';
        return;
    }

    let html = '';

    html += `<button ${currentPage === 1 ? 'disabled' : ''} onclick="goToPage(${currentPage - 1})">上一页</button>`;

    for (let i = 1; i <= totalPages; i++) {
        html += `<button class="${i === currentPage ? 'active' : ''}" onclick="goToPage(${i})">${i}</button>`;
    }

    html += `<button ${currentPage === totalPages ? 'disabled' : ''} onclick="goToPage(${currentPage + 1})">下一页</button>`;

    pagination.innerHTML = html;
}

function goToPage(page) {
    currentPage = page;
    renderRecords();
}

// Filter
function setFilter(filter) {
    currentFilter = filter;
    currentPage = 1;

    // Update filter buttons
    document.querySelectorAll('.filter-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.filter === filter);
    });

    renderRecords();
}

// Search
function handleSearch(event) {
    if (event.key === 'Enter') {
        currentSearch = document.getElementById('search-input').value;
        currentPage = 1;
        loadRecords();
    }
}

function setSearch(search) {
    currentSearch = search;
    document.getElementById('search-input').value = search;
    currentPage = 1;
    loadRecords();
}

// Highlight search text
function highlightSearch(text) {
    if (!currentSearch) return text;
    const regex = new RegExp(`(${currentSearch})`, 'gi');
    return text.replace(regex, '<span class="highlight">$1</span>');
}

// Create new consent
async function createConsent() {
    const formData = {
        patient_name: document.getElementById('patient_name').value,
        form_type: document.getElementById('form_type').value,
        operator: document.getElementById('operator').value || 'SYSTEM'
    };

    try {
        const response = await fetch(`${API_BASE}/consents`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(formData)
        });

        if (response.ok) {
            hideModals();
            document.getElementById('new-form').reset();
            loadStats();
            loadRecords();
        } else {
            alert('创建失败');
        }
    } catch (error) {
        console.error('Failed to create:', error);
        alert('创建失败');
    }
}

// State transition
async function nextState(recordId, action) {
    const actionMap = {
        'receive': '/receive',
        'sign': '/sign',
        'archive': '/archive'
    };

    try {
        const response = await fetch(`${API_BASE}/consents/${recordId}${actionMap[action]}`, {
            method: 'POST',
            headers: { 'X-Operator-ID': 'SYSTEM' }
        });

        if (response.ok) {
            loadStats();
            loadRecords();
        } else {
            alert('操作失败');
        }
    } catch (error) {
        console.error('Failed to update state:', error);
        alert('操作失败');
    }
}

// View detail
function viewDetail(recordId) {
    window.location.href = `/static/detail.html?id=${recordId}`;
}