const API_BASE = 'http://localhost:8000/api';

// Navigation Logic
const navLinks = document.querySelectorAll('.nav-links li');
const pages = document.querySelectorAll('.page-section');

navLinks.forEach(link => {
    link.addEventListener('click', () => {
        // Remove active class from all links
        navLinks.forEach(l => l.classList.remove('active'));
        // Add active class to clicked link
        link.classList.add('active');
        
        // Hide all pages
        pages.forEach(p => p.classList.remove('active'));
        // Show target page
        const targetId = link.getAttribute('data-target');
        document.getElementById(targetId).classList.add('active');

        // Load data based on page
        loadPageData(targetId);
    });
});

function toggleForm(formId) {
    const form = document.getElementById(formId);
    form.classList.toggle('hidden');
}

// Data loading router
function loadPageData(pageId) {
    if (pageId === 'dashboard') loadDashboard();
    if (pageId === 'vehicles') loadVehicles();
    if (pageId === 'drivers') loadDrivers();
    if (pageId === 'routes') loadRoutes();
    if (pageId === 'schedules') loadSchedules();
    if (pageId === 'passengers') loadPassengers();
    if (pageId === 'bookings') loadBookings();
}

// Fetch Generic
async function fetchAPI(endpoint, method = 'GET', body = null) {
    try {
        const options = {
            method,
            headers: { 'Content-Type': 'application/json' }
        };
        if (body) {
            options.body = JSON.stringify(body);
        }
        const response = await fetch(`${API_BASE}${endpoint}`, options);
        if (!response.ok) throw new Error(await response.text());
        return await response.json();
    } catch (err) {
        console.error(err);
        alert("API Error: Make sure backend is running & DB is created.");
        return null;
    }
}

// --- Dashboard ---
async function loadDashboard() {
    const data = await fetchAPI('/dashboard-stats');
    if (!data) return;
    
    document.getElementById('stat-revenue').innerText = `₹${data.revenue}`;
    document.getElementById('stat-bookings').innerText = data.total_bookings;
    document.getElementById('stat-vehicles').innerText = data.total_vehicles;
    document.getElementById('stat-max-payment').innerText = `₹${data.max_payment}`;
}

// --- Vehicles ---
async function loadVehicles() {
    const data = await fetchAPI('/vehicles');
    if (!data) return;
    
    const tbody = document.getElementById('table-vehicles');
    tbody.innerHTML = data.map(v => `
        <tr>
            <td>${v.vehicle_id}</td>
            <td>${v.registration_no}</td>
            <td>${v.model}</td>
            <td>${v.capacity}</td>
            <td><span style="color: ${v.status === 'Active' ? 'var(--success)' : 'var(--primary)'}">${v.status}</span></td>
        </tr>
    `).join('');
}

document.getElementById('formAddVehicle').addEventListener('submit', async (e) => {
    e.preventDefault();
    const payload = {
        registration_no: document.getElementById('v_reg_no').value,
        model: document.getElementById('v_model').value,
        capacity: parseInt(document.getElementById('v_capacity').value),
        status: 'Active'
    };
    
    const res = await fetchAPI('/vehicles', 'POST', payload);
    if (res) {
        document.getElementById('formAddVehicle').reset();
        toggleForm('vehicle-form');
        loadVehicles();
    }
});

// --- Drivers ---
async function loadDrivers() {
    const data = await fetchAPI('/drivers');
    if (!data) return;
    
    const tbody = document.getElementById('table-drivers');
    tbody.innerHTML = data.map(d => `
        <tr>
            <td>${d.driver_id}</td>
            <td>${d.name}</td>
            <td>${d.license_no}</td>
            <td>${d.phone}</td>
            <td>${d.experience} Yrs</td>
        </tr>
    `).join('');
}

document.getElementById('formAddDriver').addEventListener('submit', async (e) => {
    e.preventDefault();
    const payload = {
        name: document.getElementById('d_name').value,
        license_no: document.getElementById('d_license').value,
        phone: document.getElementById('d_phone').value,
        experience: parseInt(document.getElementById('d_experience').value)
    };
    
    const res = await fetchAPI('/drivers', 'POST', payload);
    if (res) {
        document.getElementById('formAddDriver').reset();
        toggleForm('driver-form');
        loadDrivers();
    }
});

// --- Routes ---
async function loadRoutes() {
    const data = await fetchAPI('/routes');
    if (!data) return;
    
    const tbody = document.getElementById('table-routes');
    tbody.innerHTML = data.map(r => `
        <tr>
            <td>#${r.route_id}</td>
            <td>${r.source}</td>
            <td>${r.destination}</td>
            <td>${r.distance} km</td>
        </tr>
    `).join('');
}

document.getElementById('formAddRoute').addEventListener('submit', async (e) => {
    e.preventDefault();
    const payload = {
        source: document.getElementById('r_source').value,
        destination: document.getElementById('r_dest').value,
        distance: parseFloat(document.getElementById('r_dist').value)
    };
    
    const res = await fetchAPI('/routes', 'POST', payload);
    if (res) {
        document.getElementById('formAddRoute').reset();
        toggleForm('route-form');
        loadRoutes();
    }
});

// --- Schedules ---
async function loadSchedules() {
    const data = await fetchAPI('/schedules');
    if (!data) return;
    
    const tbody = document.getElementById('table-schedules');
    tbody.innerHTML = data.map(s => `
        <tr>
            <td>#${s.schedule_id}</td>
            <td>${s.source} -> ${s.destination}</td>
            <td>${s.model} (ID: ${s.vehicle_id})</td>
            <td>${s.driver_name} (ID: ${s.driver_id})</td>
            <td>${new Date(s.departure_time).toLocaleString()}</td>
            <td>${new Date(s.arrival_time).toLocaleString()}</td>
        </tr>
    `).join('');
}

document.getElementById('formAddSchedule').addEventListener('submit', async (e) => {
    e.preventDefault();
    const payload = {
        route_id: parseInt(document.getElementById('s_rid').value),
        vehicle_id: parseInt(document.getElementById('s_vid').value),
        driver_id: parseInt(document.getElementById('s_did').value),
        departure_time: document.getElementById('s_dep').value.replace('T', ' '),
        arrival_time: document.getElementById('s_arr').value.replace('T', ' ')
    };
    
    const res = await fetchAPI('/schedules', 'POST', payload);
    if (res) {
        document.getElementById('formAddSchedule').reset();
        toggleForm('schedule-form');
        loadSchedules();
    }
});

// --- Passengers ---
async function loadPassengers() {
    const data = await fetchAPI('/passengers');
    if (!data) return;
    
    const tbody = document.getElementById('table-passengers');
    tbody.innerHTML = data.map(p => `
        <tr>
            <td>${p.passenger_id}</td>
            <td>${p.name}</td>
            <td>${p.phone}</td>
            <td>${p.email}</td>
        </tr>
    `).join('');
}

document.getElementById('formAddPassenger').addEventListener('submit', async (e) => {
    e.preventDefault();
    const payload = {
        name: document.getElementById('p_name').value,
        phone: document.getElementById('p_phone').value,
        email: document.getElementById('p_email').value
    };
    
    const res = await fetchAPI('/passengers', 'POST', payload);
    if (res) {
        document.getElementById('formAddPassenger').reset();
        toggleForm('passenger-form');
        loadPassengers();
    }
});

// --- Bookings ---
async function loadBookings() {
    const data = await fetchAPI('/bookings');
    if (!data) return;
    
    const tbody = document.getElementById('table-bookings');
    tbody.innerHTML = data.map(b => `
        <tr>
            <td>#${b.booking_id}</td>
            <td>${b.passenger_name}</td>
            <td>${b.source} -> ${b.destination}</td>
            <td>${b.seat_no}</td>
            <td>${b.booking_date}</td>
            <td>${b.status}</td>
        </tr>
    `).join('');
}

document.getElementById('formAddBooking').addEventListener('submit', async (e) => {
    e.preventDefault();
    const payload = {
        passenger_id: parseInt(document.getElementById('b_pid').value),
        schedule_id: parseInt(document.getElementById('b_sid').value),
        seat_no: parseInt(document.getElementById('b_seat').value),
        booking_date: document.getElementById('b_date').value
    };
    
    const res = await fetchAPI('/bookings', 'POST', payload);
    if (res) {
        document.getElementById('formAddBooking').reset();
        toggleForm('booking-form');
        loadBookings();
    }
});

// Initial Load
document.addEventListener('DOMContentLoaded', () => {
    loadDashboard();
});
