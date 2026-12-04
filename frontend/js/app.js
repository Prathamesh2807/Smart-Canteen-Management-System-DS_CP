/**
 * Smart Canteen Management System - Vanilla JS Client Application
 * Handles State, Cart, Undo Stack, REST API Sync, and Role-Based Dashboards
 */

// Dynamic API Base URL (works seamlessly whether hosted on port 8000 or custom port/proxy)
const API_BASE = window.location.protocol.startsWith('http')
  ? `${window.location.origin}/api`
  : 'http://localhost:8000/api';

// Application State
const MAX_INSTANT_PLATES = 50;
const state = {
  user: JSON.parse(localStorage.getItem('canteen_user')) || null,
  menu: [],
  popularity: [],
  cart: JSON.parse(localStorage.getItem('canteen_cart')) || [],
  activeCategory: 'All',
  searchQuery: '',
  vegOnly: false,
  availOnly: false,
  priceRange: 'all',
  sortBy: 'default',
  menuVersion: 0,
  heapFilterKey: '',
  heapSortedMenu: null,
  undoStack: JSON.parse(localStorage.getItem('canteen_undo_stack')) || [], // LIFO Order Undo Stack
  cachedUserOrders: [] // Cached orders for 1s live countdown ticking
};

function applyTheme(theme) {
  const isDark = theme === 'dark';
  document.documentElement.setAttribute('data-theme', isDark ? 'dark' : 'light');
  const iconEl = document.getElementById('theme-icon');
  const labelEl = document.getElementById('theme-label');
  const btnEl = document.getElementById('theme-toggle-btn');
  if (iconEl) iconEl.textContent = isDark ? '☀️' : '🌙';
  if (labelEl) labelEl.textContent = isDark ? 'Light' : 'Night';
  if (btnEl) btnEl.title = isDark ? 'Switch to Light Mode' : 'Switch to Night Mode';
}

function toggleTheme() {
  const current = document.documentElement.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
  const next = current === 'dark' ? 'light' : 'dark';
  localStorage.setItem('canteen_theme', next);
  applyTheme(next);
}

// Apply saved theme immediately to avoid flash
applyTheme(localStorage.getItem('canteen_theme') || 'light');

// Food Category Emojis Mapping
const categoryEmojis = {
  'Snacks': '🥟',
  'Breakfast': '🥞',
  'South Indian': '🥘',
  'Fast Food': '🍔',
  'Meals': '🍛',
  'Rolls': '🌯',
  'Beverages': '☕',
  'General': '🍽️'
};

// INITIALIZATION
document.addEventListener('DOMContentLoaded', () => {
  applyTheme(localStorage.getItem('canteen_theme') || 'light');
  renderAuthHeader();
  loadMenu();
  loadQueueStats();
  updateCartUI();
  updateUndoBanner();

  // 1-Second Live Countdown Ticker for Cancellation Timers & Undo Bar
  setInterval(() => {
    updateUndoBanner();
    if (document.getElementById('orders-section').classList.contains('active') && state.cachedUserOrders.length > 0) {
      renderStudentOrders(state.cachedUserOrders);
    }
  }, 1000);

  // Auto-refresh data from server every 8 seconds
  setInterval(() => {
    loadQueueStats();
    if (document.getElementById('orders-section').classList.contains('active')) {
      loadUserOrders();
    }
    if (document.getElementById('admin-section').classList.contains('active')) {
      loadAdminData();
    }
  }, 8000);
});

// NAVIGATION WITH BROWSER HISTORY SUPPORT
function showSection(sectionId, updateHistory = true) {
  document.querySelectorAll('.app-section').forEach(sec => sec.classList.remove('active'));
  document.querySelectorAll('.nav-btn').forEach(btn => btn.classList.remove('active'));

  const targetSection = document.getElementById(sectionId);
  if (targetSection) targetSection.classList.add('active');

  if (sectionId === 'menu-section') {
    document.getElementById('nav-menu-btn').classList.add('active');
  } else if (sectionId === 'navigation-section') {
    document.getElementById('nav-campus-btn').classList.add('active');
    const s1 = document.getElementById('campus-start-select');
    if (s1) s1.value = selectedCampusStart;
    fetchCampusRoute();
  } else if (sectionId === 'orders-section') {
    document.getElementById('nav-orders-btn').classList.add('active');
    loadUserOrders();
  } else if (sectionId === 'admin-section') {
    if (!state.user || state.user.role !== 'admin') {
      showToast('Admin access required. Please sign in as Canteen Staff.', 'warning');
      openLoginModal();
      return;
    }
    document.getElementById('nav-admin-btn').classList.add('active');
    loadAdminData();
  }

  // Push to browser history so pressing the Browser Back button navigates back to Menu instead of leaving website
  if (updateHistory) {
    history.pushState({ section: sectionId }, '', `#${sectionId}`);
  }
}

// Handle Browser Back / Forward buttons
window.addEventListener('popstate', (e) => {
  if (e.state && e.state.section) {
    showSection(e.state.section, false);
  } else {
    showSection('menu-section', false);
  }
});

// AUTHENTICATION
function renderAuthHeader() {
  const loginBtn = document.getElementById('login-modal-btn');
  const userProfile = document.getElementById('user-profile');
  const userName = document.getElementById('user-name');
  const roleBadge = document.getElementById('user-role-badge');
  const adminNav = document.getElementById('nav-admin-btn');

  if (state.user) {
    loginBtn.classList.add('hidden');
    userProfile.classList.remove('hidden');
    userName.textContent = state.user.name.split(' ')[0];
    roleBadge.textContent = state.user.role;
    
    if (state.user.role === 'admin') {
      adminNav.classList.remove('hidden');
    } else {
      adminNav.classList.add('hidden');
    }
  } else {
    loginBtn.classList.remove('hidden');
    userProfile.classList.add('hidden');
    adminNav.classList.add('hidden');
  }
}

function openLoginModal() {
  document.getElementById('login-modal').classList.remove('hidden');
  switchAuthTab('login');
}

function closeLoginModal() {
  document.getElementById('login-modal').classList.add('hidden');
}

function fillLogin(email, password) {
  document.getElementById('login-email').value = email;
  document.getElementById('login-password').value = password;
}

function switchAuthTab(tab) {
  const loginTab = document.getElementById('tab-login');
  const regTab = document.getElementById('tab-register');
  const loginView = document.getElementById('auth-login-view');
  const regView = document.getElementById('auth-register-view');
  const modalTitle = document.getElementById('auth-modal-title');

  if (tab === 'login') {
    loginTab.classList.add('active');
    regTab.classList.remove('active');
    loginView.classList.remove('hidden');
    regView.classList.add('hidden');
    if (modalTitle) modalTitle.textContent = 'Sign In to Smart Canteen';
  } else {
    loginTab.classList.remove('active');
    regTab.classList.add('active');
    loginView.classList.add('hidden');
    regView.classList.remove('hidden');
    if (modalTitle) modalTitle.textContent = 'Create New Canteen Account';
  }
}

async function handleLoginSubmit(e) {
  e.preventDefault();
  const email = document.getElementById('login-email').value.trim();
  const password = document.getElementById('login-password').value.trim();

  try {
    const res = await fetch(`${API_BASE}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password })
    });
    const data = await res.json();

    if (data.success) {
      state.user = data.user;
      localStorage.setItem('canteen_user', JSON.stringify(data.user));
      renderAuthHeader();
      closeLoginModal();
      showToast(`Welcome back, ${data.user.name}!`, 'success');
      if (data.user.role === 'admin') {
        showSection('admin-section');
      }
    } else {
      showToast(data.error || 'Login failed', 'error');
    }
  } catch (err) {
    showToast('Network error connecting to API', 'error');
  }
}

async function handleRegisterSubmit(e) {
  e.preventDefault();
  const name = document.getElementById('reg-name').value.trim();
  const email = document.getElementById('reg-email').value.trim();
  const password = document.getElementById('reg-password').value.trim();
  const role = document.getElementById('reg-role').value;

  if (!name || !email || !password) {
    showToast('Please fill all required fields.', 'warning');
    return;
  }

  try {
    const res = await fetch(`${API_BASE}/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, email, password, role })
    });
    const data = await res.json();

    if (data.success) {
      state.user = data.user;
      localStorage.setItem('canteen_user', JSON.stringify(data.user));
      renderAuthHeader();
      closeLoginModal();
      showToast(`Account created! Welcome, ${data.user.name}!`, 'success');
      
      // Clear registration inputs
      document.getElementById('reg-name').value = '';
      document.getElementById('reg-email').value = '';
      document.getElementById('reg-password').value = '';
      
      if (data.user.role === 'admin') {
        showSection('admin-section');
      }
    } else {
      showToast(data.error || 'Registration failed', 'error');
    }
  } catch (err) {
    showToast('Network error during registration', 'error');
  }
}

function logout() {
  state.user = null;
  state.cart = [];
  state.undoStack = [];
  localStorage.removeItem('canteen_user');
  localStorage.removeItem('canteen_cart');
  localStorage.removeItem('canteen_undo_stack');
  
  updateCartUI();
  updateUndoBanner();
  renderAuthHeader();
  showSection('menu-section');
  
  // Close any open modals
  document.getElementById('cart-modal').classList.add('hidden');
  document.getElementById('login-modal').classList.add('hidden');
  
  showToast('Logged out successfully. Cart cleared.', 'success');
}

// MENU & SEARCH
const MENU_CATEGORIES_ORDER = [
  'Breakfast',
  'Maharashtrian Snacks',
  'South Indian',
  'Sandwiches & Burgers',
  'Rolls & Frankie',
  'Chinese',
  'Maggi & Quick Bites',
  'Meals & Thalis',
  'Pizza',
  'Beverages',
  'Desserts & Sweets'
];

async function loadMenu() {
  const container = document.getElementById('menu-grid');
  if (container && state.menu.length === 0) {
    container.innerHTML = `<div class="loader-spinner">⏳ Loading Canteen Menu...</div>`;
  }
  try {
    const [menuRes, popRes] = await Promise.all([
      fetch(`${API_BASE}/menu`),
      fetch(`${API_BASE}/popularity`).catch(() => null)
    ]);
    const data = await menuRes.json();
    if (popRes) {
      try {
        const popData = await popRes.json();
        if (popData.success && Array.isArray(popData.popularity)) {
          state.popularity = popData.popularity;
        }
      } catch (e) {}
    }
    if (data.success) {
      state.menu = data.menu;
      state.menuVersion += 1;
      state.heapSortedMenu = null;
      state.heapFilterKey = '';
      renderPopularSection();
      renderRecentlyAddedSection();
      renderMenu();
    }
  } catch (err) {
    if (container) {
      container.innerHTML = `
        <div class="empty-state">
          <p>⚠️ Could not connect to Canteen API. Ensure backend server is running.</p>
        </div>`;
    }
  }
}

function filterCategory(cat) {
  state.activeCategory = cat;
  document.querySelectorAll('.cat-pill').forEach(btn => {
    const btnCat = btn.dataset.cat || '';
    btn.classList.toggle('active', btnCat.toLowerCase() === cat.toLowerCase());
  });
  renderMenu();
}

function handleSearch() {
  const input = document.getElementById('menu-search-input');
  state.searchQuery = input ? input.value.trim().toLowerCase() : '';
  const clearBtn = document.getElementById('clear-search-btn');
  if (clearBtn) {
    clearBtn.classList.toggle('hidden', state.searchQuery.length === 0);
  }
  renderMenu();
}

function clearMenuSearch() {
  const input = document.getElementById('menu-search-input');
  if (input) input.value = '';
  handleSearch();
}

function toggleVegFilter() {
  state.vegOnly = !state.vegOnly;
  const btn = document.getElementById('filter-veg-btn');
  if (btn) btn.classList.toggle('active', state.vegOnly);
  renderMenu();
}

function toggleAvailFilter() {
  state.availOnly = !state.availOnly;
  const btn = document.getElementById('filter-avail-btn');
  if (btn) btn.classList.toggle('active', state.availOnly);
  renderMenu();
}

function handleFilterChange() {
  const priceSel = document.getElementById('filter-price-range');
  const sortSel = document.getElementById('menu-sort-select');
  state.priceRange = priceSel ? priceSel.value : 'all';
  state.sortBy = sortSel ? sortSel.value : 'default';
  renderMenu();
}

function clearAllMenuFilters() {
  state.activeCategory = 'All';
  state.searchQuery = '';
  state.vegOnly = false;
  state.availOnly = false;
  state.priceRange = 'all';
  state.sortBy = 'default';

  const searchInput = document.getElementById('menu-search-input');
  if (searchInput) searchInput.value = '';
  const clearBtn = document.getElementById('clear-search-btn');
  if (clearBtn) clearBtn.classList.add('hidden');
  const vegBtn = document.getElementById('filter-veg-btn');
  if (vegBtn) vegBtn.classList.remove('active');
  const availBtn = document.getElementById('filter-avail-btn');
  if (availBtn) availBtn.classList.remove('active');
  const priceSel = document.getElementById('filter-price-range');
  if (priceSel) priceSel.value = 'all';
  const sortSel = document.getElementById('menu-sort-select');
  if (sortSel) sortSel.value = 'default';

  document.querySelectorAll('.cat-pill').forEach(btn => {
    btn.classList.toggle('active', (btn.dataset.cat || '') === 'All');
  });

  renderMenu();
}

function updateActiveFiltersBar() {
  const bar = document.getElementById('active-filters-bar');
  const chipsEl = document.getElementById('active-filter-chips');
  if (!bar || !chipsEl) return;

  const chips = [];
  if (state.activeCategory !== 'All') chips.push(`Category: ${state.activeCategory}`);
  if (state.searchQuery) chips.push(`Search: "${state.searchQuery}"`);
  if (state.vegOnly) chips.push('Veg Only');
  if (state.availOnly) chips.push('Available Only');
  if (state.priceRange === 'under40') chips.push('Price: Under ₹40');
  if (state.priceRange === '40to80') chips.push('Price: ₹40 – ₹80');
  if (state.priceRange === 'above80') chips.push('Price: Above ₹80');
  if (state.sortBy !== 'default') {
    const sortLabels = { 'price-asc': 'Price Low → High', 'price-desc': 'Price High → Low', 'name-asc': 'Name A → Z' };
    chips.push(`Sort: ${sortLabels[state.sortBy] || state.sortBy}`);
  }

  if (chips.length === 0) {
    bar.classList.add('hidden');
    chipsEl.innerHTML = '';
  } else {
    bar.classList.remove('hidden');
    chipsEl.innerHTML = chips.map(c => `<span class="active-filter-pill">${c}</span>`).join('');
  }
}

function buildFoodCardHtml(item, extraBadge = '') {
  const cartItem = state.cart.find(c => c.food_id === item.food_id);
  const cartQty = cartItem ? cartItem.quantity : 0;
  const imgSrc = item.image_url || 'images/food/default_food.svg';

  let actionButtonHtml = '';
  if (!item.available) {
    actionButtonHtml = `<button class="btn btn-sm btn-secondary" disabled style="opacity:0.6; cursor:not-allowed;">Sold Out</button>`;
  } else if (cartQty > 0) {
    actionButtonHtml = `
      <div class="card-qty-control">
        <button class="btn-card-qty" onclick="updateCartQty(${item.food_id}, -1)" title="Decrease">－</button>
        <span class="card-qty-value">${cartQty}</span>
        <button class="btn-card-qty" onclick="updateCartQty(${item.food_id}, 1)" title="Increase">＋</button>
      </div>
    `;
  } else {
    actionButtonHtml = `
      <button class="btn btn-add-cart btn-sm" onclick="addToCart(${item.food_id})">
        ➕ Add to Cart
      </button>
    `;
  }

  const freqBadgeHtml = cartQty > 0
    ? `<span class="food-cart-freq-badge">🛒 ${cartQty} in cart</span>`
    : (extraBadge ? `<span class="food-cart-freq-badge">${extraBadge}</span>` : '');

  const soldOutHtml = !item.available ? `<span class="food-soldout-badge">Unavailable</span>` : '';

  const prepText = item.prep_time_mins
    ? `⏱️ Est. Prep: ~${item.prep_time_mins} mins`
    : `⏱️ Prep: Not Configured`;

  const vegTitle = item.is_veg ? 'Vegetarian' : 'Non-Vegetarian';

  return `
    <div class="food-card ${cartQty > 0 ? 'in-cart' : ''} ${!item.available ? 'unavailable-card' : ''}">
      <div class="food-card-header">
        <img class="food-photo" src="${imgSrc}" alt="${item.food_name}" loading="lazy"
             onerror="this.onerror=null; this.src='images/food/default_food.svg';">
        <span class="food-category-tag">${item.category}</span>
        ${freqBadgeHtml}
        ${soldOutHtml}
      </div>
      <div class="food-card-body">
        <div style="display:flex; align-items:center; gap:7px; margin-bottom:4px;">
          <span class="veg-badge ${item.is_veg ? '' : 'nonveg'}" title="${vegTitle}"></span>
          <h4 class="food-title" style="margin-bottom:0;">${item.food_name}</h4>
        </div>
        <p class="field-hint">${prepText}</p>
        <div class="food-card-footer">
          <span class="food-price">₹${item.price.toFixed(2)}</span>
          ${actionButtonHtml}
        </div>
      </div>
    </div>
  `;
}

function renderPopularSection() {
  const sec = document.getElementById('popular-section');
  const grid = document.getElementById('popular-grid');
  if (!sec || !grid) return;

  if (!state.popularity || state.popularity.length === 0 || state.menu.length === 0) {
    sec.classList.add('hidden');
    return;
  }

  const popularCards = [];
  state.popularity.forEach(p => {
    if (p.order_count > 0) {
      const match = state.menu.find(m => m.food_name.toLowerCase() === p.food_name.toLowerCase() && m.available);
      if (match) {
        popularCards.push({ item: match, count: p.order_count });
      }
    }
  });

  if (popularCards.length === 0) {
    sec.classList.add('hidden');
    return;
  }

  sec.classList.remove('hidden');
  grid.innerHTML = popularCards.slice(0, 8).map(x => buildFoodCardHtml(x.item, `🔥 ${x.count} ordered`)).join('');
}

function renderRecentlyAddedSection() {
  const sec = document.getElementById('recently-added-section');
  const grid = document.getElementById('recently-added-grid');
  if (!sec || !grid || state.menu.length === 0) {
    if (sec) sec.classList.add('hidden');
    return;
  }

  const withDates = state.menu
    .filter(m => m.created_at)
    .map(m => ({ item: m, ts: new Date(String(m.created_at).replace(' ', 'T')).getTime() }))
    .filter(x => !Number.isNaN(x.ts));

  if (withDates.length === 0) {
    sec.classList.add('hidden');
    return;
  }

  const minTs = Math.min(...withDates.map(x => x.ts));
  const recentOnly = withDates
    .filter(x => x.ts > minTs + 60000)
    .sort((a, b) => b.ts - a.ts || b.item.food_id - a.item.food_id);

  if (recentOnly.length === 0) {
    sec.classList.add('hidden');
    return;
  }

  sec.classList.remove('hidden');
  grid.innerHTML = recentOnly.slice(0, 8).map(x => buildFoodCardHtml(x.item, '🆕 New')).join('');
}

let heapSortRequestSeq = 0;

function renderMenuItemsOutput(container, countEl, items, suffixLabel = '') {
  if (countEl) {
    countEl.textContent = `Showing ${items.length} of ${state.menu.length} menu items${suffixLabel}`;
  }

  if (items.length === 0) {
    container.innerHTML = `
      <div class="empty-state" style="text-align: center; padding: 48px 20px;">
        <p style="font-size: 36px; margin-bottom: 8px;">🍽️</p>
        <h3>No food items found matching your filters</h3>
        <p class="field-hint" style="margin-bottom: 16px;">Try clearing your search or adjusting category and price filters.</p>
        <button class="btn btn-primary btn-sm" onclick="clearAllMenuFilters()">✕ Clear All Filters</button>
      </div>`;
    return;
  }

  if (state.activeCategory === 'All' && !state.searchQuery && state.sortBy === 'default') {
    const allCats = [...MENU_CATEGORIES_ORDER];
    items.forEach(it => {
      if (!allCats.includes(it.category)) allCats.push(it.category);
    });

    const sectionsHtml = allCats.map(cat => {
      const catItems = items.filter(i => i.category === cat);
      if (catItems.length === 0) return '';
      return `
        <div class="category-section-block">
          <div class="category-section-header">
            <h3>${cat}</h3>
            <span class="category-count-pill">${catItems.length} items</span>
          </div>
          <div class="menu-grid">
            ${catItems.map(i => buildFoodCardHtml(i)).join('')}
          </div>
        </div>
      `;
    }).join('');

    container.innerHTML = sectionsHtml;
  } else {
    container.innerHTML = `<div class="menu-grid">${items.map(i => buildFoodCardHtml(i)).join('')}</div>`;
  }
}

async function fetchHeapSortedMenu(filterKey, container, countEl) {
  const seq = ++heapSortRequestSeq;
  container.innerHTML = `<div class="loader-spinner">⏳ Sorting menu via C++ Max Heap...</div>`;

  const params = new URLSearchParams({
    category: state.activeCategory,
    q: state.searchQuery,
    veg: state.vegOnly ? '1' : '0',
    available: state.availOnly ? '1' : '0',
    price_range: state.priceRange
  });

  try {
    const res = await fetch(`${API_BASE}/menu/sorted-high-to-low?${params.toString()}`);
    const data = await res.json();
    if (seq !== heapSortRequestSeq || state.sortBy !== 'price-desc') {
      return;
    }
    if (!res.ok || !data.success || !Array.isArray(data.menu)) {
      const errMsg = (data && data.error) || 'C++ Max Heap sorting failed.';
      showToast(errMsg, 'error');
      container.innerHTML = `
        <div class="empty-state" style="text-align: center; padding: 48px 20px;">
          <p style="font-size: 32px; margin-bottom: 8px;">⚠️</p>
          <h3>C++ Max Heap Sorting Unavailable</h3>
          <p class="field-hint">${errMsg}</p>
        </div>`;
      if (countEl) countEl.textContent = '';
      return;
    }

    state.heapFilterKey = filterKey;
    state.heapSortedMenu = data.menu;
    renderMenuItemsOutput(container, countEl, data.menu, ' • Sorted by C++ Max Heap');
  } catch (err) {
    if (seq !== heapSortRequestSeq) return;
    showToast('Network error calling C++ Max Heap endpoint.', 'error');
    container.innerHTML = `
      <div class="empty-state" style="text-align: center; padding: 48px 20px;">
        <p style="font-size: 32px; margin-bottom: 8px;">⚠️</p>
        <h3>Could not fetch C++ Max Heap sorted menu</h3>
        <p class="field-hint">Ensure the backend server and C++ executable are running.</p>
      </div>`;
  }
}

function renderMenu() {
  const container = document.getElementById('menu-grid');
  const countEl = document.getElementById('menu-results-count');
  if (!container) return;

  updateActiveFiltersBar();

  const isFiltered = state.activeCategory !== 'All' || state.searchQuery || state.vegOnly || state.availOnly || state.priceRange !== 'all';
  const popSec = document.getElementById('popular-section');
  const recSec = document.getElementById('recently-added-section');
  if (popSec && state.popularity.length > 0) popSec.classList.toggle('hidden', isFiltered || state.sortBy !== 'default');
  if (recSec) {
    if (isFiltered || state.sortBy !== 'default') recSec.classList.add('hidden');
    else renderRecentlyAddedSection();
  }

  // Price High -> Low MUST be sorted in C++ via Max Heap (never sorted in JS)
  if (state.sortBy === 'price-desc') {
    const filterKey = JSON.stringify([
      state.menuVersion,
      state.activeCategory,
      state.searchQuery,
      state.vegOnly,
      state.availOnly,
      state.priceRange
    ]);
    if (state.heapFilterKey === filterKey && Array.isArray(state.heapSortedMenu)) {
      renderMenuItemsOutput(container, countEl, state.heapSortedMenu, ' • Sorted by C++ Max Heap');
    } else {
      fetchHeapSortedMenu(filterKey, container, countEl);
    }
    return;
  }

  let items = [...state.menu];

  if (state.activeCategory !== 'All') {
    items = items.filter(i => i.category.toLowerCase() === state.activeCategory.toLowerCase());
  }
  if (state.searchQuery) {
    items = items.filter(i => i.food_name.toLowerCase().includes(state.searchQuery) || i.category.toLowerCase().includes(state.searchQuery));
  }
  if (state.vegOnly) {
    items = items.filter(i => i.is_veg);
  }
  if (state.availOnly) {
    items = items.filter(i => i.available);
  }
  if (state.priceRange === 'under40') {
    items = items.filter(i => i.price < 40);
  } else if (state.priceRange === '40to80') {
    items = items.filter(i => i.price >= 40 && i.price <= 80);
  } else if (state.priceRange === 'above80') {
    items = items.filter(i => i.price > 80);
  }

  if (state.sortBy === 'price-asc') {
    items.sort((a, b) => a.price - b.price);
  } else if (state.sortBy === 'name-asc') {
    items.sort((a, b) => a.food_name.localeCompare(b.food_name));
  }

  renderMenuItemsOutput(container, countEl, items);
}

// SHOPPING CART
function toggleCartModal() {
  const modal = document.getElementById('cart-modal');
  modal.classList.toggle('hidden');
  renderCart();
}

function addToCart(foodId) {
  if (!state.user) {
    showToast('Please sign in to add items to your cart.', 'warning');
    openLoginModal();
    return;
  }

  const item = state.menu.find(m => m.food_id === foodId);
  if (!item) return;
  if (!item.available) {
    showToast(`${item.food_name} is currently unavailable.`, 'warning');
    return;
  }

  const prevCount = getCartPlateCount();
  const existing = state.cart.find(c => c.food_id === foodId);
  if (existing) {
    existing.quantity += 1;
  } else {
    state.cart.push({
      food_id: item.food_id,
      food_name: item.food_name,
      price: item.price,
      quantity: 1
    });
  }

  saveCart();
  updateCartUI();
  renderMenu();
  const newCount = getCartPlateCount();
  if (prevCount <= MAX_INSTANT_PLATES && newCount > MAX_INSTANT_PLATES) {
    showToast(`Over ${MAX_INSTANT_PLATES} plates! You have to give an advance order for such requirements.`, 'warning');
  } else {
    showToast(`Added ${item.food_name} to cart!`, 'success');
  }
}

function getCartPlateCount() {
  return state.cart.reduce((sum, item) => sum + item.quantity, 0);
}

function updateCartQty(foodId, delta) {
  const idx = state.cart.findIndex(c => c.food_id === foodId);
  if (idx === -1) return;

  const prevCount = getCartPlateCount();
  state.cart[idx].quantity += delta;
  if (state.cart[idx].quantity <= 0) {
    state.cart.splice(idx, 1);
  }

  saveCart();
  updateCartUI();
  renderCart();
  renderMenu();
  const newCount = getCartPlateCount();
  if (prevCount <= MAX_INSTANT_PLATES && newCount > MAX_INSTANT_PLATES) {
    showToast(`Over ${MAX_INSTANT_PLATES} plates! You have to give an advance order for such requirements.`, 'warning');
  }
}

function saveCart() {
  localStorage.setItem('canteen_cart', JSON.stringify(state.cart));
}

function updateCartUI() {
  const totalCount = state.cart.reduce((sum, item) => sum + item.quantity, 0);
  document.getElementById('cart-badge').textContent = totalCount;
}

function renderCart() {
  const list = document.getElementById('cart-items-list');
  const subtotalEl = document.getElementById('cart-subtotal');
  const totalEl = document.getElementById('cart-total');
  const facultyBox = document.getElementById('cart-faculty-priority-box');
  const studentBox = document.getElementById('cart-student-notice');

  // Toggle priority controls according to role
  if (state.user && (state.user.role === 'faculty' || state.user.role === 'admin')) {
    if (facultyBox) facultyBox.classList.remove('hidden');
    if (studentBox) studentBox.classList.add('hidden');
  } else {
    if (facultyBox) facultyBox.classList.add('hidden');
    if (studentBox) studentBox.classList.remove('hidden');
  }

  const bulkWarning = document.getElementById('cart-bulk-warning');
  const bulkCountEl = document.getElementById('cart-bulk-count');
  const prepEl = document.getElementById('cart-prep-estimate');

  const cartWalkEl = document.getElementById('cart-walk-estimate');
  const cartStartEl = document.getElementById('cart-start-node');
  if (cartStartEl) cartStartEl.value = selectedCampusStart;

  if (state.cart.length === 0) {
    if (bulkWarning) bulkWarning.classList.add('hidden');
    if (cartWalkEl) cartWalkEl.textContent = '—';
    if (prepEl) prepEl.textContent = '—';
    list.innerHTML = `
      <div style="text-align: center; padding: 40px; color: var(--text-muted);">
        <p style="font-size: 36px; margin-bottom: 8px;">🛒</p>
        <p>Your cart is empty.</p>
        <p class="field-hint">Add some delicious dishes from the menu!</p>
      </div>`;
    subtotalEl.textContent = '₹0.00';
    totalEl.textContent = '₹0.00';
    return;
  }

  updateCartPrepEstimate();

  const totalPlates = getCartPlateCount();
  if (bulkWarning) {
    if (totalPlates > MAX_INSTANT_PLATES) {
      if (bulkCountEl) bulkCountEl.textContent = totalPlates;
      bulkWarning.classList.remove('hidden');
    } else {
      bulkWarning.classList.add('hidden');
    }
  }

  const subtotal = state.cart.reduce((sum, i) => sum + (i.price * i.quantity), 0);
  subtotalEl.textContent = `₹${subtotal.toFixed(2)}`;
  totalEl.textContent = `₹${subtotal.toFixed(2)}`;

  list.innerHTML = state.cart.map(item => `
    <div class="cart-item">
      <div class="cart-item-info">
        <span class="cart-item-name">${item.food_name}</span>
        <span class="cart-item-price">₹${item.price.toFixed(2)} each</span>
      </div>
      <div class="cart-qty-ctrl">
        <button class="qty-btn" onclick="updateCartQty(${item.food_id}, -1)">-</button>
        <strong>${item.quantity}</strong>
        <button class="qty-btn" onclick="updateCartQty(${item.food_id}, 1)">+</button>
      </div>
    </div>
  `).join('');
}

// CHECKOUT & PLACE ORDER (INTEGRATION WITH ORDERS & ORDER_ITEMS)
async function checkoutOrder() {
  if (state.cart.length === 0) {
    showToast('Cart is empty', 'warning');
    return;
  }

  if (!state.user) {
    showToast('Please login to place an order', 'warning');
    openLoginModal();
    return;
  }

  const totalPlates = getCartPlateCount();
  if (totalPlates > MAX_INSTANT_PLATES) {
    showToast(`Order has ${totalPlates} plates (limit ${MAX_INSTANT_PLATES}). You have to give an advance order for such requirements.`, 'warning');
    return;
  }

  const priorityEl = document.getElementById('cart-priority-chk');
  const isPriority = priorityEl ? priorityEl.checked : false;

  const paymentMethodRadio = document.querySelector('input[name="payment_method"]:checked');
  const paymentMethod = paymentMethodRadio ? paymentMethodRadio.value : 'Cash';

  const payload = {
    user_id: state.user.user_id,
    priority: isPriority ? 3 : 0,
    payment_method: paymentMethod,
    items: state.cart.map(c => ({
      food_name: c.food_name,
      quantity: c.quantity,
      price: c.price
    }))
  };

  try {
    const res = await fetch(`${API_BASE}/orders/place`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const data = await res.json();

    if (data.success) {
      showToast(`Order #${data.order_id} placed (${paymentMethod})!`, 'success');
      
      // Push to Undo Stack (LIFO for rollback)
      pushUndoAction({
        order_id: data.order_id,
        items: [...state.cart],
        timestamp: Date.now()
      });

      // Clear cart
      state.cart = [];
      saveCart();
      updateCartUI();
      renderMenu();
      toggleCartModal();
      loadQueueStats();
      showSection('orders-section');

      if (paymentMethod === 'Online / UPI') {
        openUpiQrModal(data.order_id, data.total_price);
      }
    } else {
      showToast(data.error || 'Failed to place order', 'error');
    }
  } catch (err) {
    showToast('Network error placing order', 'error');
  }
}

// LIFO UNDO STACK IMPLEMENTATION
function pushUndoAction(action) {
  state.undoStack.push(action);
  localStorage.setItem('canteen_undo_stack', JSON.stringify(state.undoStack));
  updateUndoBanner();
}

function updateUndoBanner() {
  const banner = document.getElementById('undo-bar');
  if (state.undoStack.length === 0) {
    banner.classList.add('hidden');
    return;
  }

  const last = state.undoStack[state.undoStack.length - 1];
  const elapsedSec = Math.floor((Date.now() - (last.timestamp || Date.now())) / 1000);
  const remainingSec = Math.max(0, 60 - elapsedSec);

  if (remainingSec > 0) {
    banner.classList.remove('hidden');
    banner.querySelector('span').innerHTML = `⚠️ Just placed Order #${last.order_id} by mistake? Undo available for <strong style="color: #c2410c;">${remainingSec}s</strong>`;
  } else {
    // Expired after 1 minute
    state.undoStack = [];
    localStorage.removeItem('canteen_undo_stack');
    banner.classList.add('hidden');
  }
}

async function undoLastOrderAction() {
  if (state.undoStack.length === 0) return;
  const lastAction = state.undoStack.pop();
  localStorage.setItem('canteen_undo_stack', JSON.stringify(state.undoStack));
  updateUndoBanner();

  try {
    const res = await fetch(`${API_BASE}/orders/cancel`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ order_id: lastAction.order_id })
    });
    const data = await res.json();
    if (data.success) {
      showToast(`Order #${lastAction.order_id} was successfully undone/cancelled!`, 'success');
      loadUserOrders();
      loadQueueStats();
    } else {
      showToast(data.error || 'Could not undo order', 'error');
    }
  } catch (err) {
    showToast('Failed to contact server for undo', 'error');
  }
}

// USER ORDERS HISTORY
async function loadUserOrders() {
  if (!state.user) return;
  try {
    const res = await fetch(`${API_BASE}/orders?user_id=${state.user.user_id}`);
    const data = await res.json();
    if (data.success) {
      state.cachedUserOrders = data.orders || [];
      renderStudentOrders(state.cachedUserOrders);
      updateOrdersDepartureCard();
    }
  } catch (err) {
    console.error('Error fetching orders:', err);
  }
}

function renderStudentOrders(orders) {
  const tbody = document.getElementById('student-orders-tbody');
  if (orders.length === 0) {
    tbody.innerHTML = `<tr><td colspan="8" style="text-align:center; padding: 24px;">No past orders found.</td></tr>`;
    return;
  }

  const now = Date.now();

  tbody.innerHTML = orders.map(o => {
    const itemDetails = (o.items && o.items.length > 0)
      ? o.items.map(i => `${i.item_name} (x${i.quantity})`).join(', ')
      : o.order_type;

    let cancelCell = '-';
    if (o.status === 'pending') {
      let orderTime = o.created_at ? new Date(o.created_at.replace(' ', 'T')).getTime() : now;
      let elapsedSec = Math.floor((now - orderTime) / 1000);
      let remainingSec = Math.max(0, 60 - elapsedSec);

      if (remainingSec > 0) {
        cancelCell = `
          <div style="display: flex; flex-direction: column; gap: 4px; align-items: flex-start;">
            <button class="btn btn-sm btn-danger" onclick="cancelStudentOrder(${o.order_id})">
              Cancel Order
            </button>
            <span class="field-hint" style="color: #ea580c; font-weight: 700; font-size: 11px;">
              ⏱️ ${remainingSec}s left
            </span>
          </div>`;
      } else {
        cancelCell = `<span class="field-hint" title="1-minute cancellation window elapsed">🔒 Kitchen Cooking</span>`;
      }
    }

    const payStatus = o.payment_status || 'Pending';
    const payMethod = o.payment_method || 'Cash';
    const payBadgeClass = payStatus.toLowerCase() === 'paid' ? 'status-served' : 'status-pending';

    return `
      <tr>
        <td><strong>#${o.order_id}</strong></td>
        <td>${itemDetails}</td>
        <td>${o.priority > 0 ? '<span class="priority-tag">⭐ Priority</span>' : 'Standard'}</td>
        <td><strong>₹${o.total_price.toFixed(2)}</strong></td>
        <td>
          <div style="font-size: 12px; font-weight: 600;">${payMethod}</div>
          <span class="status-badge ${payBadgeClass}" style="font-size: 10px; padding: 2px 6px;">${payStatus}</span>
        </td>
        <td>${o.created_at || 'Just now'}</td>
        <td><span class="status-badge status-${o.status}">${o.status}</span></td>
        <td>${cancelCell}</td>
      </tr>
    `;
  }).join('');
}

async function cancelStudentOrder(orderId) {
  if (!confirm(`Are you sure you want to cancel Order #${orderId}?`)) return;

  try {
    const res = await fetch(`${API_BASE}/orders/cancel`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ order_id: orderId })
    });
    const data = await res.json();
    if (data.success) {
      showToast(`Order #${orderId} cancelled within 1-minute window.`, 'success');
      loadUserOrders();
      loadQueueStats();
    } else {
      showToast(data.error || 'Failed to cancel', 'error');
    }
  } catch (err) {
    showToast('Network error cancelling order', 'error');
  }
}

// ADMIN QUEUES & MANAGEMENT
async function loadQueueStats() {
  try {
    const res = await fetch(`${API_BASE}/queues`);
    const data = await res.json();
    if (data.success) {
      document.getElementById('stat-normal-count').textContent = data.normal_queue.length;
      document.getElementById('stat-priority-count').textContent = data.priority_queue.length;
    }
  } catch (err) {
    // offline
  }
}

async function loadAdminData() {
  try {
    // 1. Queues
    const qRes = await fetch(`${API_BASE}/queues`);
    const qData = await qRes.json();
    if (qData.success) {
      renderAdminQueues(qData.normal_queue, qData.priority_queue);
    }

    // 2. All Orders
    const oRes = await fetch(`${API_BASE}/orders`);
    const oData = await oRes.json();
    if (oData.success) {
      renderAdminAllOrders(oData.orders);
    }

    // 3. Popularity
    const pRes = await fetch(`${API_BASE}/popularity`);
    const pData = await pRes.json();
    if (pData.success) {
      renderPopularity(pData.popularity);
    }

    // 4. Menu Table
    renderAdminMenuTable();

    // 5. Walking Times & Buffer Config
    loadWalkTimesConfig();
  } catch (err) {
    console.error('Error loading admin data', err);
  }
}

function renderAdminQueues(normal, priority) {
  const prioList = document.getElementById('priority-queue-list');
  const normList = document.getElementById('normal-queue-list');

  if (priority.length === 0) {
    prioList.innerHTML = `<p class="field-hint">No priority orders pending in queue.</p>`;
  } else {
    prioList.innerHTML = priority.map((o, idx) => `
      <div class="queue-item priority">
        <div>
          <div class="q-order-title">#${o.order_id} - ${o.student_name} <span class="priority-tag">P-${o.priority}</span></div>
          <div class="q-order-details">${o.items ? o.items.map(i => `${i.item_name} x${i.quantity}`).join(', ') : o.order_type} • ₹${o.total_price} • <span style="font-size:11px; font-weight:700;">${o.payment_method || 'Cash'}: ${o.payment_status || 'Pending'}</span></div>
        </div>
        <span class="field-hint">Queue #${idx + 1}</span>
      </div>
    `).join('');
  }

  if (normal.length === 0) {
    normList.innerHTML = `<p class="field-hint">No standard orders waiting in FIFO queue.</p>`;
  } else {
    normList.innerHTML = normal.map((o, idx) => `
      <div class="queue-item">
        <div>
          <div class="q-order-title">#${o.order_id} - ${o.student_name}</div>
          <div class="q-order-details">${o.items ? o.items.map(i => `${i.item_name} x${i.quantity}`).join(', ') : o.order_type} • ₹${o.total_price} • <span style="font-size:11px; font-weight:700;">${o.payment_method || 'Cash'}: ${o.payment_status || 'Pending'}</span></div>
        </div>
        <span class="field-hint">FIFO #${idx + 1}</span>
      </div>
    `).join('');
  }
}

function renderAdminAllOrders(orders) {
  const tbody = document.getElementById('admin-all-orders-tbody');
  tbody.innerHTML = orders.slice(0, 20).map(o => {
    const payStatus = o.payment_status || 'Pending';
    const payMethod = o.payment_method || 'Cash';
    const payBadgeClass = payStatus.toLowerCase() === 'paid' ? 'status-served' : 'status-pending';

    let actionBtns = [];
    if (payStatus !== 'Paid' && o.status !== 'cancelled') {
      actionBtns.push(`<button class="btn btn-sm btn-primary" onclick="markOrderPaid(${o.order_id})" title="Confirm Payment">Mark Paid</button>`);
    }
    if (o.status === 'pending') {
      actionBtns.push(`<button class="btn btn-sm btn-secondary" onclick="updateAdminOrderStatus(${o.order_id}, 'preparing')">Preparing</button>`);
    } else if (o.status === 'preparing') {
      actionBtns.push(`<button class="btn btn-sm btn-secondary" onclick="updateAdminOrderStatus(${o.order_id}, 'ready')">Ready</button>`);
    } else if (o.status === 'ready') {
      actionBtns.push(`<button class="btn btn-sm btn-secondary" onclick="updateAdminOrderStatus(${o.order_id}, 'completed')">Complete</button>`);
    } else if (o.status === 'cancelled') {
      actionBtns.push(`<button class="btn btn-sm btn-secondary" onclick="restoreAdminOrder(${o.order_id})">Restore</button>`);
    }
    const actionBtn = actionBtns.length > 0 ? actionBtns.join(' ') : '-';

    return `
      <tr>
        <td><strong>#${o.order_id}</strong></td>
        <td>${o.student_name}</td>
        <td>${o.priority > 0 ? 'VIP' : 'Standard'}</td>
        <td>₹${o.total_price.toFixed(2)}</td>
        <td>
          <div style="font-size: 11px; font-weight:600;">${payMethod}</div>
          <span class="status-badge ${payBadgeClass}" style="font-size: 10px; padding: 2px 6px;">${payStatus}</span>
        </td>
        <td><span class="status-badge status-${o.status}">${o.status}</span></td>
        <td>${actionBtn}</td>
      </tr>
    `;
  }).join('');
}

async function markOrderPaid(orderId) {
  if (!state.user || state.user.role !== 'admin') {
    showToast('Only canteen staff/admin can mark orders as paid', 'warning');
    return;
  }

  try {
    const res = await fetch(`${API_BASE}/orders/update-payment`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        order_id: orderId,
        payment_status: 'Paid',
        admin_id: state.user.user_id
      })
    });
    const data = await res.json();
    if (data.success) {
      showToast(`Order #${orderId} payment marked as Paid!`, 'success');
      loadAdminData();
      loadUserOrders();
    } else {
      showToast(data.error || 'Failed to update payment status', 'error');
    }
  } catch (err) {
    showToast('Network error updating payment', 'error');
  }
}

function renderPopularity(popData) {
  const container = document.getElementById('popularity-chart-list');
  if (popData.length === 0) {
    container.innerHTML = `<p class="field-hint">No popularity metrics collected yet.</p>`;
    return;
  }
  const maxCount = Math.max(...popData.map(p => p.order_count), 1);

  container.innerHTML = popData.slice(0, 6).map(p => {
    const pct = (p.order_count / maxCount) * 100;
    return `
      <div class="pop-item">
        <span class="pop-name">${p.food_name}</span>
        <div class="pop-bar-bg">
          <div class="pop-bar-fill" style="width: ${pct}%"></div>
        </div>
        <span class="pop-count">${p.order_count}</span>
      </div>
    `;
  }).join('');
}

function renderAdminMenuTable() {
  const tbody = document.getElementById('admin-menu-tbody');
  if (!tbody) return;

  const q = (document.getElementById('admin-menu-search')?.value || '').trim().toLowerCase();
  const catFilter = document.getElementById('admin-menu-cat-filter')?.value || 'All';
  const availFilter = document.getElementById('admin-menu-avail-filter')?.value || 'all';
  const vegFilter = document.getElementById('admin-menu-veg-filter')?.value || 'all';

  let rows = [...state.menu];
  if (q) rows = rows.filter(m => m.food_name.toLowerCase().includes(q) || m.category.toLowerCase().includes(q));
  if (catFilter !== 'All') rows = rows.filter(m => m.category === catFilter);
  if (availFilter === 'available') rows = rows.filter(m => m.available);
  if (availFilter === 'unavailable') rows = rows.filter(m => !m.available);
  if (vegFilter === 'veg') rows = rows.filter(m => m.is_veg);
  if (vegFilter === 'nonveg') rows = rows.filter(m => !m.is_veg);

  if (rows.length === 0) {
    tbody.innerHTML = `<tr><td colspan="8" style="text-align:center; padding: 20px;" class="field-hint">No menu items match the selected admin filters.</td></tr>`;
    return;
  }

  tbody.innerHTML = rows.map(m => {
    const prepLabel = m.prep_time_mins ? `~${m.prep_time_mins} mins` : '<span class="field-hint">Not Configured</span>';
    const thumbSrc = m.image_url || 'images/food/default_food.svg';
    return `
    <tr>
      <td><strong>#${m.food_id}</strong></td>
      <td><img class="admin-thumb-img" src="${thumbSrc}" alt="${m.food_name}" onerror="this.onerror=null; this.src='images/food/default_food.svg';"></td>
      <td>
        <div style="display:flex; align-items:center; gap:6px;">
          <span class="veg-badge ${m.is_veg ? '' : 'nonveg'}"></span>
          <span>${m.food_name}</span>
        </div>
      </td>
      <td>${m.category}</td>
      <td>₹${m.price.toFixed(2)}</td>
      <td>${prepLabel}</td>
      <td>
        <button class="btn btn-sm ${m.available ? 'btn-secondary' : 'btn-warning'}" onclick="toggleAdminAvailability(${m.food_id}, ${!m.available})">
          ${m.available ? '✅ Available' : '❌ Unavailable'}
        </button>
      </td>
      <td>
        <button class="btn btn-sm btn-secondary" onclick="openEditMenuModal(${m.food_id})">Edit</button>
        <button class="btn btn-sm btn-danger" onclick="deleteMenuItem(${m.food_id})">Delete</button>
      </td>
    </tr>
  `;
  }).join('');
}

async function toggleAdminAvailability(foodId, nextAvailable) {
  try {
    const res = await fetch(`${API_BASE}/menu/toggle-availability`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ food_id: foodId, available: nextAvailable })
    });
    const data = await res.json();
    if (data.success) {
      showToast(`Item #${foodId} marked ${nextAvailable ? 'Available' : 'Unavailable'}`, 'success');
      await loadMenu();
      loadAdminData();
    } else {
      showToast(data.error || 'Failed to toggle availability', 'error');
    }
  } catch (e) {
    showToast('Network error updating availability', 'error');
  }
}

async function processNextOrder(queueType) {
  try {
    const res = await fetch(`${API_BASE}/orders/process-next`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ queue: queueType })
    });
    const data = await res.json();
    if (data.success) {
      showToast(`Processed & served Order #${data.processed_order_id}!`, 'success');
      loadAdminData();
      loadQueueStats();
    } else {
      showToast(data.error || 'No pending orders', 'warning');
    }
  } catch (err) {
    showToast('Failed to process order', 'error');
  }
}

async function restoreAdminOrder(orderId) {
  try {
    const res = await fetch(`${API_BASE}/orders/restore`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ order_id: orderId })
    });
    const data = await res.json();
    if (data.success) {
      showToast(`Order #${orderId} restored to Pending!`, 'success');
      loadAdminData();
      loadQueueStats();
    }
  } catch (err) {
    showToast('Failed to restore order', 'error');
  }
}

// MENU CRUD MODALS
function openAddMenuModal() {
  document.getElementById('menu-modal-title').textContent = 'Add New Food Item';
  document.getElementById('menu-form-id').value = '';
  document.getElementById('menu-form-name').value = '';
  document.getElementById('menu-form-category').value = 'Breakfast';
  document.getElementById('menu-form-price').value = '';
  const prepInput = document.getElementById('menu-form-prep-time');
  prepInput.value = '';
  prepInput.required = true;
  document.getElementById('prep-required-star').textContent = '*';
  document.getElementById('menu-form-image-url').value = '';
  document.getElementById('menu-form-is-veg').checked = true;
  document.getElementById('menu-form-available').checked = true;
  document.getElementById('menu-modal').classList.remove('hidden');
}

function openEditMenuModal(foodId) {
  const item = state.menu.find(m => m.food_id === foodId);
  if (!item) return;

  document.getElementById('menu-modal-title').textContent = 'Edit Food Item';
  document.getElementById('menu-form-id').value = item.food_id;
  document.getElementById('menu-form-name').value = item.food_name;
  document.getElementById('menu-form-category').value = item.category;
  document.getElementById('menu-form-price').value = item.price;
  const prepInput = document.getElementById('menu-form-prep-time');
  prepInput.value = item.prep_time_mins ? item.prep_time_mins : '';
  prepInput.required = false;
  document.getElementById('prep-required-star').textContent = '(optional if seeded)';
  document.getElementById('menu-form-image-url').value = item.image_url || '';
  document.getElementById('menu-form-is-veg').checked = item.is_veg !== false;
  document.getElementById('menu-form-available').checked = item.available;
  document.getElementById('menu-modal').classList.remove('hidden');
}

function closeMenuModal() {
  document.getElementById('menu-modal').classList.add('hidden');
}

async function handleMenuFormSubmit(e) {
  e.preventDefault();
  const fid = document.getElementById('menu-form-id').value;
  const name = document.getElementById('menu-form-name').value.trim();
  const category = document.getElementById('menu-form-category').value.trim();
  const price = parseFloat(document.getElementById('menu-form-price').value);
  const rawPrep = document.getElementById('menu-form-prep-time').value.trim();
  const image_url = document.getElementById('menu-form-image-url').value.trim();
  const is_veg = document.getElementById('menu-form-is-veg').checked;
  const available = document.getElementById('menu-form-available').checked;

  if (!name) {
    showToast('Food name cannot be empty.', 'error');
    return;
  }
  if (!category) {
    showToast('Category is mandatory.', 'error');
    return;
  }
  if (Number.isNaN(price) || price < 0) {
    showToast('Price must be valid and non-negative.', 'error');
    return;
  }

  let prep_time_mins = null;
  if (!fid && !rawPrep) {
    showToast('Preparation time in minutes is mandatory when adding a new item.', 'error');
    return;
  }
  if (rawPrep) {
    prep_time_mins = parseInt(rawPrep, 10);
    if (Number.isNaN(prep_time_mins) || prep_time_mins <= 0) {
      showToast('Preparation time must be a positive number.', 'error');
      return;
    }
  }

  if (image_url) {
    const lowerUrl = image_url.toLowerCase();
    const isHttp = lowerUrl.startsWith('http://') || lowerUrl.startsWith('https://');
    const isLocal = lowerUrl.startsWith('images/') || lowerUrl.startsWith('/images/');
    if (!isHttp && !isLocal) {
      showToast('Image URL must start with http://, https://, or images/.', 'error');
      return;
    }
  }

  const endpoint = fid ? `${API_BASE}/menu/update` : `${API_BASE}/menu/add`;
  const payload = fid
    ? { food_id: fid, name, category, price, available, prep_time_mins, is_veg, image_url }
    : { name, category, price, available, prep_time_mins, is_veg, image_url };

  try {
    const res = await fetch(endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (data.success) {
      showToast(data.message || 'Menu updated!', 'success');
      closeMenuModal();
      await loadMenu();
      if (document.getElementById('admin-section').classList.contains('active')) {
        loadAdminData();
      }
    } else {
      showToast(data.error || 'Action failed', 'error');
    }
  } catch (err) {
    showToast('Network error saving menu item', 'error');
  }
}

async function deleteMenuItem(foodId) {
  if (!confirm(`Are you sure you want to delete Menu Item #${foodId}?`)) return;

  try {
    const res = await fetch(`${API_BASE}/menu/delete`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ food_id: foodId })
    });
    const data = await res.json();
    if (data.success) {
      showToast('Item deleted successfully', 'success');
      await loadMenu();
      loadAdminData();
    } else {
      showToast(data.error || 'Failed to delete', 'error');
    }
  } catch (err) {
    showToast('Network error deleting item', 'error');
  }
}

// BACKDROP & HELPERS
function handleModalBackdrop(e, modalId) {
  if (e.target.id === modalId) {
    document.getElementById(modalId).classList.add('hidden');
  }
}

// LIVE QUEUE INSPECTOR MODAL LOGIC
let currentQueueTab = 'priority';
let cachedQueueData = { normal_queue: [], priority_queue: [] };

async function openLiveQueueModal() {
  document.getElementById('live-queue-modal').classList.remove('hidden');
  await refreshLiveQueueModal();
}

function closeLiveQueueModal() {
  document.getElementById('live-queue-modal').classList.add('hidden');
}

function switchQueueModalTab(tab) {
  currentQueueTab = tab;
  document.getElementById('tab-prio-btn').classList.toggle('active', tab === 'priority');
  document.getElementById('tab-norm-btn').classList.toggle('active', tab === 'normal');
  renderQueueModalContent();
}

async function refreshLiveQueueModal() {
  try {
    const res = await fetch(`${API_BASE}/queues`);
    const data = await res.json();
    if (data.success) {
      cachedQueueData = data;
      document.getElementById('modal-prio-badge').textContent = data.priority_queue.length;
      document.getElementById('modal-norm-badge').textContent = data.normal_queue.length;
      document.getElementById('stat-normal-count').textContent = data.normal_queue.length;
      document.getElementById('stat-priority-count').textContent = data.priority_queue.length;
      renderQueueModalContent();
    }
  } catch (err) {
    console.error('Error fetching live queues:', err);
  }
}

function renderQueueModalContent() {
  const container = document.getElementById('modal-queue-content');
  const queue = currentQueueTab === 'priority' ? cachedQueueData.priority_queue : cachedQueueData.normal_queue;

  if (queue.length === 0) {
    container.innerHTML = `
      <div style="text-align: center; padding: 36px; color: var(--text-muted);">
        <p style="font-size: 32px; margin-bottom: 6px;">🎉</p>
        <p>No orders currently waiting in this queue!</p>
        <p class="field-hint">All orders have been prepared or dispatched.</p>
      </div>`;
    return;
  }

  container.innerHTML = queue.map((o, idx) => `
    <div class="queue-item ${o.priority > 0 ? 'priority' : ''}">
      <div>
        <div class="q-order-title">
          #${o.order_id} - ${o.student_name} 
          ${o.priority > 0 ? `<span class="priority-tag">P-${o.priority}</span>` : '<span class="status-badge status-pending">Pending</span>'}
        </div>
        <div class="q-order-details">
          ${o.items && o.items.length > 0 ? o.items.map(i => `${i.item_name} x${i.quantity}`).join(', ') : o.order_type} • ₹${o.total_price.toFixed(2)}
        </div>
      </div>
      <span class="field-hint" style="font-weight: 700;">Position #${idx + 1}</span>
    </div>
  `).join('');
}

function showToast(msg, type = 'info') {
  const container = document.getElementById('toast-container');
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  toast.innerHTML = `<span>${msg}</span>`;
  container.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = '0';
    setTimeout(() => toast.remove(), 250);
  }, 3500);
}


// ==========================================
// UPI QR CODE PAYMENT MODAL & POLLING
// ==========================================
let upiPollInterval = null;

async function openUpiQrModal(orderId, totalPrice) {
  const modal = document.getElementById('upi-qr-modal');
  const pendingView = document.getElementById('upi-qr-pending-view');
  const completedView = document.getElementById('upi-qr-completed-view');
  const qrContainer = document.getElementById('upi-qr-code');
  const fallbackLink = document.getElementById('upi-fallback-link');

  if (!modal || !qrContainer) return;

  const formattedAmt = `₹${Number(totalPrice).toFixed(2)}`;
  document.getElementById('upi-order-id').textContent = `#${orderId}`;
  document.getElementById('upi-order-amount').textContent = formattedAmt;
  document.getElementById('upi-done-order-id').textContent = `#${orderId}`;
  document.getElementById('upi-done-amount').textContent = formattedAmt;

  pendingView.classList.remove('hidden');
  completedView.classList.add('hidden');
  qrContainer.innerHTML = '';

  // Use LAN IP when accessed from localhost so a phone on the same Wi-Fi can scan & open the link
  let baseUrl = window.location.origin;
  if (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') {
    try {
      const infoRes = await fetch(`${API_BASE}/server-info`);
      const info = await infoRes.json();
      if (info.success && info.lan_ip && info.lan_ip !== '127.0.0.1') {
        baseUrl = `http://${info.lan_ip}:${info.port || 8000}`;
      }
    } catch (e) {
      // Fallback to window.location.origin
    }
  }

  const payUrl = `${baseUrl}/pay.html?order_id=${orderId}`;
  fallbackLink.href = payUrl;
  fallbackLink.textContent = payUrl;

  if (typeof QRCode !== 'undefined') {
    new QRCode(qrContainer, {
      text: payUrl,
      width: 200,
      height: 200,
      colorDark: '#0f172a',
      colorLight: '#ffffff',
      correctLevel: QRCode.CorrectLevel.M
    });
  } else {
    qrContainer.innerHTML = `<p style="color:#0f172a;font-size:12px;">QR library unavailable. Use the link below.</p>`;
  }

  modal.classList.remove('hidden');

  if (upiPollInterval) clearInterval(upiPollInterval);
  upiPollInterval = setInterval(async () => {
    try {
      const res = await fetch(`${API_BASE}/orders/payment-status?order_id=${orderId}`);
      const data = await res.json();
      if (data.success && data.order && data.order.payment_status === 'Paid') {
        clearInterval(upiPollInterval);
        upiPollInterval = null;
        pendingView.classList.add('hidden');
        completedView.classList.remove('hidden');
        showToast(`UPI Payment completed for Order #${orderId}!`, 'success');
        loadUserOrders();
        if (state.user && state.user.role === 'admin') {
          loadAdminData();
        }
      }
    } catch (e) {
      // Ignore transient poll errors
    }
  }, 2000);
}

function closeUpiQrModal() {
  const modal = document.getElementById('upi-qr-modal');
  if (modal) modal.classList.add('hidden');
  if (upiPollInterval) {
    clearInterval(upiPollInterval);
    upiPollInterval = null;
  }
}

// =========================================================================
// CAMPUS NAVIGATION (C++ GRAPH & DIJKSTRA), PREP TIME & SMART DEPARTURE
// =========================================================================
let selectedCampusStart = localStorage.getItem('canteen_start_node') || 'B1';

function onStartLocationChange(nodeId) {
  selectedCampusStart = nodeId;
  localStorage.setItem('canteen_start_node', nodeId);
  const s1 = document.getElementById('campus-start-select');
  const s2 = document.getElementById('orders-start-node');
  const s3 = document.getElementById('cart-start-node');
  if (s1 && s1.value !== nodeId) s1.value = nodeId;
  if (s2 && s2.value !== nodeId) s2.value = nodeId;
  if (s3 && s3.value !== nodeId) s3.value = nodeId;

  if (document.getElementById('navigation-section').classList.contains('active')) {
    fetchCampusRoute();
  }
  if (document.getElementById('orders-section').classList.contains('active')) {
    updateOrdersDepartureCard();
  }
  const cartModal = document.getElementById('cart-modal');
  if (cartModal && !cartModal.classList.contains('hidden') && state.cart.length > 0) {
    updateCartPrepEstimate();
  }
}

function formatWalkTimeDisplay(routeData, walkData) {
  if (routeData && routeData.alreadyAtDestination) {
    return '0 mins (Already at Canteen)';
  }
  if (walkData && walkData.allConfigured) {
    const m = walkData.totalWalkMins;
    return `~${m} ${m === 1 ? 'min' : 'mins'} walk`;
  }
  return 'Not configured yet';
}

async function refreshCampusMapWalkLabels() {
  try {
    const res = await fetch(`${API_BASE}/navigation/config`);
    const data = await res.json();
    if (!data.success || !Array.isArray(data.edges)) return;
    data.edges.forEach(edge => {
      const labelEl = document.getElementById(`edge-label-${edge.edge_key}`);
      if (labelEl) {
        labelEl.textContent = edge.walk_time_mins !== null ? `${edge.walk_time_mins}m` : '—';
      }
    });
  } catch (e) {
    // Keep default SVG labels if config endpoint fails
  }
}

function selectCampusStart(nodeId) {
  onStartLocationChange(nodeId);
}

function highlightCampusRouteOnSvg(path, startNode) {
  document.querySelectorAll('.campus-edge').forEach(el => el.classList.remove('active-edge'));
  document.querySelectorAll('.campus-node').forEach(el => {
    el.classList.remove('active-start', 'active-path');
  });

  if (startNode) {
    const startEl = document.getElementById(`node-${startNode}`);
    if (startEl) startEl.classList.add('active-start');
  }

  if (!Array.isArray(path) || path.length === 0) return;

  path.forEach((nodeId, idx) => {
    const nEl = document.getElementById(`node-${nodeId}`);
    if (nEl && idx > 0) nEl.classList.add('active-path');

    if (idx < path.length - 1) {
      const a = path[idx];
      const b = path[idx + 1];
      const e1 = document.getElementById(`edge-${a}-${b}`);
      const e2 = document.getElementById(`edge-${b}-${a}`);
      if (e1) e1.classList.add('active-edge');
      if (e2) e2.classList.add('active-edge');
    }
  });
}

async function fetchCampusRoute() {
  const selectEl = document.getElementById('campus-start-select');
  const startNode = selectEl ? selectEl.value : selectedCampusStart;
  selectedCampusStart = startNode;

  const detailsEl = document.getElementById('campus-route-details');
  if (!detailsEl) return;

  try {
    // Call C++ Dijkstra via thin Python bridge; also pass active order or cart for Smart Departure
    const activeOrder = (state.cachedUserOrders || []).find(o => ['pending', 'preparing', 'ready'].includes(o.status));
    const items = activeOrder ? (activeOrder.items || []) : state.cart;
    const orderStatus = activeOrder ? activeOrder.status : 'pending';
    const elapsedMins = activeOrder ? (activeOrder.elapsed_status_mins || 0) : 0;

    let routeData;
    let estimateData = null;

    if (items && items.length > 0) {
      const estRes = await fetch(`${API_BASE}/orders/estimate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          start: startNode,
          items,
          order_status: orderStatus,
          elapsed_mins: elapsedMins
        })
      });
      estimateData = await estRes.json();
      routeData = estimateData.route;
    } else {
      const res = await fetch(`${API_BASE}/navigation/route?start=${encodeURIComponent(startNode)}`);
      routeData = await res.json();
    }

    if (!routeData || !routeData.success) {
      highlightCampusRouteOnSvg([], startNode);
      detailsEl.innerHTML = `<p style="color:#b91c1c; font-weight:600;">${(routeData && routeData.message) || 'Could not compute route.'}</p>`;
      return;
    }

    highlightCampusRouteOnSvg(routeData.path, routeData.start);

    const chipsHtml = routeData.path
      .map((n, idx) => `<span class="route-chip">${n}</span>${idx < routeData.path.length - 1 ? '<span>→</span>' : ''}`)
      .join('');

    let depHtml = '';
    if (estimateData && estimateData.departure) {
      const dep = estimateData.departure;
      const prep = estimateData.prep;
      const depClass = dep.statusCode === 'READY_NOW' || dep.statusCode === 'LEAVE_NOW' || dep.statusCode === 'AT_CANTEEN'
        ? 'dep-ready'
        : (dep.available ? 'dep-wait' : 'dep-disabled');

      const prepLine = prep.configuredCount > 0
        ? `<div style="margin-bottom:6px;"><strong>Est. Prep:</strong> ~${prep.remainingPrepMins} min(s) <span class="field-hint">(${prep.explanation})</span></div>`
        : `<div style="margin-bottom:6px;"><strong>Est. Prep:</strong> Not Configured</div>`;

      depHtml = `
        <div class="departure-box ${depClass}">
          ${prepLine}
          <div><strong>Smart Departure:</strong> ${dep.recommendation}</div>
        </div>
      `;
    } else {
      depHtml = `<div class="departure-box dep-disabled">Add items to cart or place an order to see preparation &amp; departure recommendations.</div>`;
    }

    const selectElSync = document.getElementById('campus-start-select');
    if (selectElSync && selectElSync.value !== startNode) selectElSync.value = startNode;
    refreshCampusMapWalkLabels();

    const walkData = (estimateData && estimateData.walk) || routeData.walk;
    const walkTimeDisplay = formatWalkTimeDisplay(routeData, walkData);

    detailsEl.innerHTML = `
      <div><strong>Start:</strong> ${routeData.start} &nbsp;|&nbsp; <strong>Destination:</strong> ${routeData.destination}</div>
      <div class="route-path-chips">${chipsHtml}</div>
      <div class="route-weight-box">🚶 <strong>Time to Reach Canteen:</strong> ${walkTimeDisplay}</div>
      ${depHtml}
    `;
  } catch (err) {
    detailsEl.innerHTML = `<p style="color:#b91c1c;">Failed to fetch C++ route calculation.</p>`;
  }
}

async function updateCartPrepEstimate() {
  const prepEl = document.getElementById('cart-prep-estimate');
  const walkEl = document.getElementById('cart-walk-estimate');
  if (state.cart.length === 0) return;

  try {
    const res = await fetch(`${API_BASE}/orders/estimate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        start: selectedCampusStart,
        items: state.cart,
        order_status: 'pending',
        elapsed_mins: 0
      })
    });
    const data = await res.json();
    if (walkEl && data.success) {
      walkEl.textContent = formatWalkTimeDisplay(data.route, data.walk);
    }
    if (prepEl && data.success && data.prep) {
      const p = data.prep;
      if (p.configuredCount === 0) {
        prepEl.textContent = 'Not Configured';
      } else if (p.hasUnconfiguredItems) {
        prepEl.textContent = `~${p.estimatedPrepMins} mins (${p.unconfiguredCount} item Not Configured)`;
      } else {
        prepEl.textContent = `~${p.estimatedPrepMins} mins (Provisional Est.)`;
      }
      prepEl.title = p.explanation || '';
    }
  } catch (e) {
    if (walkEl) walkEl.textContent = 'Unavailable';
    if (prepEl) prepEl.textContent = 'Unavailable';
  }
}

async function updateOrdersDepartureCard() {
  const container = document.getElementById('orders-departure-summary');
  const startSel = document.getElementById('orders-start-node');
  if (startSel) startSel.value = selectedCampusStart;
  if (!container) return;

  const activeOrder = (state.cachedUserOrders || []).find(o => ['pending', 'preparing', 'ready'].includes(o.status));
  if (!activeOrder) {
    container.innerHTML = `<p class="field-hint">No active (pending / preparing / ready) orders right now. Place an order to view its C++ prep &amp; departure recommendation.</p>`;
    return;
  }

  try {
    const res = await fetch(`${API_BASE}/orders/estimate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        start: selectedCampusStart,
        items: activeOrder.items || [],
        order_status: activeOrder.status,
        elapsed_mins: activeOrder.elapsed_status_mins || 0
      })
    });
    const data = await res.json();
    if (!data.success) return;

    const r = data.route;
    const p = data.prep;
    const w = data.walk;
    const d = data.departure;
    const depClass = d.statusCode === 'READY_NOW' || d.statusCode === 'LEAVE_NOW' || d.statusCode === 'AT_CANTEEN'
      ? 'dep-ready'
      : (d.available ? 'dep-wait' : 'dep-disabled');

    const walkTimeText = formatWalkTimeDisplay(r, w);

    container.innerHTML = `
      <div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:10px; margin-bottom:10px;">
        <div><strong>Active Order #${activeOrder.order_id}</strong> (<span class="status-badge status-${activeOrder.status}">${activeOrder.status}</span>)</div>
        <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
          <span><strong>Route:</strong> ${r.path.join(' → ')} &nbsp;•&nbsp; <strong>Time to Reach Canteen:</strong> ${walkTimeText}</span>
          <button class="btn btn-sm btn-secondary" onclick="showSection('navigation-section')">🗺️ View on Map</button>
        </div>
      </div>
      <div class="departure-box ${depClass}">
        <div style="margin-bottom:4px;"><strong>Est. Prep Time:</strong> ${p.configuredCount > 0 ? `~${p.remainingPrepMins} min(s) remaining (${p.explanation})` : 'Not Configured'}</div>
        <div><strong>Smart Departure:</strong> ${d.recommendation}</div>
      </div>
    `;
  } catch (e) {
    container.innerHTML = `<p class="field-hint">Unable to compute C++ departure estimate right now.</p>`;
  }
}

async function updateAdminOrderStatus(orderId, status) {
  if (!state.user || state.user.role !== 'admin') return;
  try {
    const res = await fetch(`${API_BASE}/orders/update-status`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ order_id: orderId, status, admin_id: state.user.user_id })
    });
    const data = await res.json();
    if (data.success) {
      showToast(`Order #${orderId} marked as ${status}`, 'success');
      loadAdminData();
      loadQueueStats();
    } else {
      showToast(data.error || 'Failed to update status', 'error');
    }
  } catch (e) {
    showToast('Network error updating status', 'error');
  }
}

async function loadWalkTimesConfig() {
  const grid = document.getElementById('admin-walk-times-grid');
  const bufInput = document.getElementById('admin-safety-buffer');
  if (!grid) return;

  try {
    const res = await fetch(`${API_BASE}/navigation/config`);
    const data = await res.json();
    if (!data.success) return;

    if (bufInput) bufInput.value = data.safety_buffer_mins;
    grid.innerHTML = data.edges.map(e => `
      <div class="walk-edge-item">
        <div>
          <strong>${e.edge_key}</strong>
          <div class="field-hint" style="margin:0;">Graph weight: ${e.graph_weight}</div>
        </div>
        <input type="number" class="walk-edge-input" data-edge="${e.edge_key}" min="1" max="60" step="1"
               value="${e.walk_time_mins !== null ? e.walk_time_mins : ''}" placeholder="mins">
      </div>
    `).join('');
  } catch (e) {
    grid.innerHTML = `<p class="field-hint">Could not load walking-time config.</p>`;
  }
}

async function saveWalkTimesConfig() {
  if (!state.user || state.user.role !== 'admin') {
    showToast('Admin access required', 'warning');
    return;
  }
  const bufVal = parseInt(document.getElementById('admin-safety-buffer').value || '2', 10);
  const edges = Array.from(document.querySelectorAll('.walk-edge-input')).map(inp => ({
    edge_key: inp.dataset.edge,
    walk_time_mins: inp.value.trim() ? parseInt(inp.value.trim(), 10) : null
  }));

  try {
    const res = await fetch(`${API_BASE}/navigation/walk-times`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ admin_id: state.user.user_id, safety_buffer_mins: bufVal, edges })
    });
    const data = await res.json();
    if (data.success) {
      showToast('Walking times and safety buffer saved!', 'success');
      refreshCampusMapWalkLabels();
    } else {
      showToast(data.error || 'Failed to save walking times', 'error');
    }
  } catch (e) {
    showToast('Network error saving walking times', 'error');
  }
}
