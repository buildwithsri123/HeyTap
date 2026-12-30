import { api, refreshCsrf } from "./api.js";

const state = {
  stations: [],
  trains: [],
  selectedTrain: null,
  selectedClass: null,
  journeyDate: "",
  passengerCount: 1,
  bookingStep: "passengers",
  requestId: "",
  passengers: []
};

const $ = (selector) => document.querySelector(selector);

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function toast(message) {
  const element = $("#toast");
  element.textContent = message;
  element.classList.add("show");
  window.setTimeout(() => element.classList.remove("show"), 3200);
}

function errorMessage(error) {
  return error?.error?.message || "An unexpected error occurred.";
}

function todayIso() {
  const date = new Date();
  const offset = date.getTimezoneOffset();
  return new Date(date.getTime() - offset * 60000).toISOString().slice(0, 10);
}

function tomorrowIso() {
  const date = new Date();
  date.setDate(date.getDate() + 1);
  const offset = date.getTimezoneOffset();
  return new Date(date.getTime() - offset * 60000).toISOString().slice(0, 10);
}

async function loadStations() {
  try {
    const response = await api.stations();
    state.stations = response.data;
    $("#stationList").innerHTML = state.stations
      .map((station) => `<option value="${escapeHtml(station.name)}">${escapeHtml(station.code)} - ${escapeHtml(station.city)}</option>`)
      .join("");
  } catch (error) {
    toast(errorMessage(error));
  }
}

function renderResults() {
  const container = $("#results");
  const classFilter = $("#travelClass").value;
  const journeys = state.trains.map((train) => {
    const classes = classFilter
      ? train.classes.filter((item) => item.name === classFilter)
      : train.classes;
    if (!classes.length) return "";
    return `
      <article class="train-card">
        <div class="train-meta">
          <span class="train-name">${escapeHtml(train.name)}</span>
          <span class="train-number">${escapeHtml(train.number)} · ${escapeHtml(train.source_station.name)} to ${escapeHtml(train.destination_station.name)}</span>
          <span class="route-caption">${escapeHtml(train.operating_days.join(" · "))}</span>
        </div>
        <div class="journey-row" aria-label="${escapeHtml(train.departure)} to ${escapeHtml(train.arrival)}, duration ${escapeHtml(train.duration)}">
          <div><div class="time">${escapeHtml(train.departure)}</div><div class="route-caption">${escapeHtml(train.source_station.code)}</div></div>
          <div><div class="duration">${escapeHtml(train.duration)}</div><div class="journey-line"></div></div>
          <div><div class="time">${escapeHtml(train.arrival)}</div><div class="route-caption">${escapeHtml(train.destination_station.code)}${train.arrival_day_offset ? ` · +${train.arrival_day_offset} day${train.arrival_day_offset === 1 ? "" : "s"}` : ""}</div></div>
        </div>
        <div class="class-options">
          ${classes.map((item) => `
            <button class="class-option" type="button" data-train-id="${escapeHtml(train.id)}" data-class-name="${escapeHtml(item.name)}" ${item.seats_available < 1 ? "disabled" : ""}>
              <span class="class-info"><strong>${escapeHtml(item.name)}</strong><span>${escapeHtml(item.availability)}</span></span>
              <span class="fare"><strong>₹${Number(item.fare).toLocaleString("en-IN")}</strong><span class="route-caption">per passenger</span></span>
            </button>
          `).join("")}
        </div>
      </article>
    `;
  }).join("");
  container.innerHTML = journeys || `<article class="empty-state"><h3>No matching trains</h3><p>Try another route or remove the class filter.</p></article>`;
  container.querySelectorAll(".class-option").forEach((button) => {
    button.addEventListener("click", () => openBooking(button.dataset.trainId, button.dataset.className));
  });
}

async function searchTrains(event) {
  if (event) event.preventDefault();
  const origin = $("#origin").value.trim();
  const destination = $("#destination").value.trim();
  const journeyDate = $("#journeyDate").value;
  if (!origin || !destination || !journeyDate) {
    toast("Enter origin, destination and journey date.");
    return;
  }
  state.journeyDate = journeyDate;
  $("#results").innerHTML = `<article class="empty-state"><h3>Searching trains</h3><p>Checking available demonstration routes.</p></article>`;
  try {
    const response = await api.search({
      origin,
      destination,
      journey_date: journeyDate,
      travel_class: $("#travelClass").value,
      sort: $("#sortSelect").value
    });
    state.trains = response.data.trains;
    $("#resultsTitle").textContent = `${origin} to ${destination} · ${journeyDate}`;
    $("#sortControl").hidden = false;
    renderResults();
  } catch (error) {
    state.trains = [];
    $("#results").innerHTML = `<article class="empty-state"><h3>Unable to search</h3><p>${escapeHtml(errorMessage(error))}</p></article>`;
  }
}

function passengerTemplate(index) {
  return `
    <fieldset class="passenger-block">
      <legend>Passenger ${index + 1}${index ? `<button class="remove-passenger" type="button" data-remove-passenger="${index}" aria-label="Remove passenger ${index + 1}">Remove</button>` : ""}</legend>
      <div class="passenger-grid">
        <div class="field"><label for="passengerName${index}">Full name</label><input id="passengerName${index}" name="name" minlength="2" maxlength="80" required></div>
        <div class="field"><label for="passengerAge${index}">Age</label><input id="passengerAge${index}" name="age" type="number" min="1" max="120" required></div>
        <div class="field"><label for="passengerGender${index}">Gender</label><select id="passengerGender${index}" name="gender" required><option value="">Select</option><option>Male</option><option>Female</option><option>Other</option></select></div>
      </div>
      <div class="field berth-field"><label for="berth${index}">Berth preference</label><select id="berth${index}" name="berth_preference"><option>No Preference</option><option>Lower</option><option>Middle</option><option>Upper</option><option>Side Lower</option><option>Side Upper</option></select></div>
    </fieldset>
  `;
}

function openBooking(trainId, className) {
  state.selectedTrain = state.trains.find((train) => train.id === trainId);
  state.selectedClass = state.selectedTrain.classes.find((item) => item.name === className);
  state.passengerCount = 1;
  state.bookingStep = "passengers";
  state.requestId = crypto.randomUUID();
  state.passengers = [];
  $("#selectedTrainSummary").innerHTML = `
    <strong>${escapeHtml(state.selectedTrain.name)} · ${escapeHtml(state.selectedTrain.number)}</strong>
    <div>${escapeHtml(state.selectedTrain.source_station.name)} → ${escapeHtml(state.selectedTrain.destination_station.name)} · ${escapeHtml(state.journeyDate)}</div>
    <div>${escapeHtml(className)} · ₹${Number(state.selectedClass.fare).toLocaleString("en-IN")} per passenger</div>
  `;
  $("#passengerFields").innerHTML = passengerTemplate(0);
  $("#bookingDialogTitle").textContent = "Passenger details";
  $("#bookingSubmit").textContent = "Review booking";
  $("#addPassenger").hidden = false;
  document.querySelectorAll("[data-booking-step]").forEach((step) => {
    step.classList.toggle("active-step", step.dataset.bookingStep === "passengers");
  });
  $("#bookingError").textContent = "";
  $("#bookingDialog").showModal();
  $("#passengerName0").focus();
}

function addPassenger() {
  if (state.passengerCount >= 6) {
    toast("A maximum of six passengers is allowed.");
    return;
  }
  const index = state.passengerCount;
  state.passengerCount += 1;
  $("#passengerFields").insertAdjacentHTML("beforeend", passengerTemplate(index));
}

async function submitBooking(event) {
  event.preventDefault();
  const form = $("#bookingForm");
  if (state.bookingStep === "passengers") {
    if (!form.reportValidity()) return;
    const blocks = [...document.querySelectorAll(".passenger-block")];
    state.passengers = blocks.map((block) => ({
      name: block.querySelector('[name="name"]').value.trim(),
      age: block.querySelector('[name="age"]').value,
      gender: block.querySelector('[name="gender"]').value,
      berth_preference: block.querySelector('[name="berth_preference"]').value
    }));
    state.bookingStep = "review";
    $("#bookingDialogTitle").textContent = "Review your booking";
    $("#passengerFields").innerHTML = `
      <section class="review-card">
        <h3>${escapeHtml(state.selectedTrain.name)} · ${escapeHtml(state.selectedTrain.number)}</h3>
        <p>${escapeHtml(state.selectedTrain.source_station.name)} to ${escapeHtml(state.selectedTrain.destination_station.name)} · ${escapeHtml(state.journeyDate)}</p>
        <p>${escapeHtml(state.selectedClass.name)} · ${state.passengers.length} passenger${state.passengers.length === 1 ? "" : "s"}</p>
        <ul>${state.passengers.map((passenger) => `<li>${escapeHtml(passenger.name)} · age ${escapeHtml(passenger.age)} · ${escapeHtml(passenger.berth_preference)}</li>`).join("")}</ul>
        <strong>Total demonstration fare: ₹${(Number(state.selectedClass.fare) * state.passengers.length).toLocaleString("en-IN")}</strong>
      </section>
      <p class="notice">This saves a pending demonstration booking only. No payment, live railway reservation or berth assignment is performed.</p>
      <button class="button button-secondary full-width" id="editPassengers" type="button">Edit passenger details</button>
    `;
    $("#addPassenger").hidden = true;
    $("#bookingSubmit").textContent = "Create pending demonstration booking";
    document.querySelectorAll("[data-booking-step]").forEach((step) => {
      step.classList.toggle("active-step", step.dataset.bookingStep === "review");
    });
    $("#bookingError").textContent = "";
    $("#bookingSubmit").focus();
    return;
  }

  const submitButton = $("#bookingSubmit");
  submitButton.disabled = true;
  try {
    const response = await api.createBooking({
      train_id: state.selectedTrain.id,
      journey_date: state.journeyDate,
      selected_class: state.selectedClass.name,
      request_id: state.requestId,
      passengers: state.passengers
    });
    $("#bookingDialog").close();
    toast(`Pending demonstration booking ${response.data.reference} created.`);
    await loadBookings();
    await searchTrains();
  } catch (error) {
    $("#bookingError").textContent = errorMessage(error);
  } finally {
    submitButton.disabled = false;
  }
}

async function loadBookings() {
  try {
    const response = await api.bookings();
    renderBookings(response.data);
  } catch (error) {
    $("#bookingList").innerHTML = `<article class="empty-state"><h3>Unable to load bookings</h3><p>${escapeHtml(errorMessage(error))}</p></article>`;
  }
}

function renderBookings(bookings) {
  if (!bookings.length) {
    $("#bookingList").innerHTML = `<article class="empty-state"><h3>No bookings yet</h3><p>Create a demonstration booking to see it in your travel desk.</p></article>`;
    return;
  }
  $("#bookingList").innerHTML = bookings.map((booking) => `
    <article class="booking-card">
      <div>
        <span class="status ${escapeHtml(booking.status)}">${escapeHtml(booking.status)}</span>
        <h3>${escapeHtml(booking.train_name)} · ${escapeHtml(booking.train_number)}</h3>
        <div class="route-caption">${escapeHtml(booking.origin.name)} → ${escapeHtml(booking.destination.name)} · ${escapeHtml(booking.journey_date)}</div>
      </div>
      <div>
        <strong>${escapeHtml(booking.reference)}</strong>
        <div class="route-caption">${escapeHtml(booking.selected_class)} · ${booking.passengers.length} passenger${booking.passengers.length === 1 ? "" : "s"}</div>
        <div class="route-caption">₹${Number(booking.fare).toLocaleString("en-IN")}</div>
      </div>
      ${booking.status === "cancelled"
        ? `<button class="button button-secondary" type="button" disabled>Cancelled</button>`
        : `<button class="button button-danger cancel-button" type="button" data-booking-id="${escapeHtml(booking.id)}">Cancel booking</button>`}
    </article>
  `).join("");
  document.querySelectorAll(".cancel-button").forEach((button) => {
    button.addEventListener("click", async () => {
      if (!window.confirm("Cancel this demonstration booking?")) return;
      try {
        await api.cancelBooking(button.dataset.bookingId, "Cancelled from My bookings");
        toast("Booking cancelled.");
        await loadBookings();
        await searchTrains();
      } catch (error) {
        toast(errorMessage(error));
      }
    });
  });
}

async function initialise() {
  $("#journeyDate").value = tomorrowIso();
  $("#journeyDate").min = todayIso();
  await refreshCsrf();
  await loadStations();
  await loadBookings();

  $("#searchForm").addEventListener("submit", searchTrains);
  $("#sortSelect").addEventListener("change", () => {
    if (state.trains.length) searchTrains();
  });
  $("#travelClass").addEventListener("change", () => {
    if (state.trains.length) searchTrains();
  });
  $("#swapStations").addEventListener("click", () => {
    const origin = $("#origin");
    const destination = $("#destination");
    [origin.value, destination.value] = [destination.value, origin.value];
  });
  $("#bookingForm").addEventListener("submit", submitBooking);
  $("#addPassenger").addEventListener("click", addPassenger);
  $("#bookingForm").addEventListener("click", (event) => {
    if (event.target.id === "editPassengers") {
      state.bookingStep = "passengers";
      $("#bookingDialogTitle").textContent = "Passenger details";
      $("#passengerFields").innerHTML = state.passengers
        .map((passenger, index) => passengerTemplate(index))
        .join("");
      state.passengers.forEach((passenger, index) => {
        const block = document.querySelectorAll(".passenger-block")[index];
        block.querySelector('[name="name"]').value = passenger.name;
        block.querySelector('[name="age"]').value = passenger.age;
        block.querySelector('[name="gender"]').value = passenger.gender;
        block.querySelector('[name="berth_preference"]').value = passenger.berth_preference;
      });
      $("#addPassenger").hidden = false;
      $("#bookingSubmit").textContent = "Review booking";
      document.querySelectorAll("[data-booking-step]").forEach((step) => {
        step.classList.toggle("active-step", step.dataset.bookingStep === "passengers");
      });
    }
    const removeButton = event.target.closest("[data-remove-passenger]");
    if (removeButton) {
      const index = Number(removeButton.dataset.removePassenger);
      removeButton.closest(".passenger-block").remove();
      [...document.querySelectorAll(".passenger-block")].forEach((block, nextIndex) => {
        block.querySelector("legend").firstChild.textContent = `Passenger ${nextIndex + 1}`;
        block.querySelectorAll("input, select, label").forEach((element) => {
          const suffix = element.id || element.htmlFor;
          if (suffix) {
            const updated = suffix.replace(/\d+$/, String(nextIndex));
            if (element.id) element.id = updated;
            if (element.htmlFor) element.htmlFor = updated;
          }
        });
        const remove = block.querySelector("[data-remove-passenger]");
        if (nextIndex === 0 && remove) remove.remove();
        else if (remove) {
          remove.dataset.removePassenger = nextIndex;
          remove.setAttribute("aria-label", `Remove passenger ${nextIndex + 1}`);
        }
      });
      state.passengerCount -= 1;
    }
  });
  $("#historyNav").addEventListener("click", () => {
    document.querySelector("#my-bookings").scrollIntoView({ behavior: "smooth" });
  });
  $("#exportButton").addEventListener("click", () => {
    window.location.assign("/api/exports/train-bookings.csv");
  });
}

initialise();
