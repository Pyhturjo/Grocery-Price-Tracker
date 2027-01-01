// All words on the site, as [English, German].
const WORDS = {
  addReceipt: ["Add receipt", "Bon eintragen"],
  myReceipts: ["My receipts", "Meine Bons"],
  account: ["Account", "Konto"],
  login: ["Log in", "Anmelden"],
  logout: ["Log out", "Abmelden"],
  signup: ["Sign up", "Registrieren"],
  privacy: ["Privacy", "Datenschutz"],
  postcodeData: ["Postcode data:", "Postleitzahlen:"],

  product: ["Product", "Produkt"],
  place: ["Postcode or city", "PLZ oder Ort"],
  search: ["Search", "Suchen"],
  distance: ["Distance", "Entfernung"],
  within: ["Within", "Umkreis"],
  productExample: ["e.g. milk", "z. B. Milch"],
  placeExample: ["e.g. 10827", "z. B. 10827"],
  cheapestShop: ["Cheapest shop", "Günstigster Markt"],
  lowestPrice: ["Lowest price", "Günstigster Preis"],
  shop: ["Shop", "Markt"],
  price: ["Price", "Preis"],
  perUnit: ["per {unit}", "pro {unit}"],
  perUnitHead: ["Per {unit}", "Pro {unit}"],
  piece: ["piece", "Stück"],
  pieces: ["pcs", "Stück"],
  allProducts: ["All products", "Alle Produkte"],
  priceNote: [
    "Prices come from receipts that shoppers added in the last 90 days. Distances are approximate.",
    "Die Preise stammen von Bons, die in den letzten 90 Tagen eingetragen wurden. Entfernungen sind ungefähr.",
  ],
  noPrices: ["No prices found.", "Keine Preise gefunden."],
  noPricesNear: [
    "No prices found near {place}. Try a larger distance.",
    "Keine Preise in der Nähe von {place} gefunden. Wähle einen größeren Umkreis.",
  ],
  beFirst: ["Add a receipt", "Trag einen Bon ein"],
  loading: ["Loading…", "Lädt…"],
  slow: [
    "The server is starting. This can take a minute.",
    "Der Server startet gerade. Das kann eine Minute dauern.",
  ],
  choosePlace: [
    "Several places have this name. Which one do you mean?",
    "Mehrere Orte heißen so. Welchen meinst du?",
  ],
  unknownPlace: [
    "We don't know this place. Try a postcode.",
    "Diesen Ort kennen wir nicht. Versuch es mit einer Postleitzahl.",
  ],
  unknownProduct: ["This product doesn't exist.", "Dieses Produkt gibt es nicht."],
  shopsNear: ["Shops near {place}", "Märkte in der Nähe von {place}"],
  shopsAll: ["Shops in Germany", "Märkte in Deutschland"],
  history: ["Lowest price per {unit}", "Günstigster Preis pro {unit}"],
  onePrice: [
    "There is only one price so far: {price} on {date}.",
    "Bisher gibt es nur einen Preis: {price} am {date}.",
  ],
  lowestOn: ["{date}: {price}", "{date}: {price}"],
  showTable: ["Show as table", "Als Tabelle zeigen"],
  date: ["Date", "Datum"],

  email: ["Email", "E-Mail"],
  password: ["Password", "Passwort"],
  passwordRule: ["At least 10 characters", "Mindestens 10 Zeichen"],
  noAccount: ["No account yet?", "Noch kein Konto?"],
  haveAccount: ["Already have an account?", "Schon ein Konto?"],
  signupPrivacy: ["How we use your data:", "So nutzen wir deine Daten:"],
  wrongLogin: ["Wrong email or password.", "E-Mail oder Passwort ist falsch."],
  tooManyLogins: [
    "Too many failed logins. Try again in 15 minutes.",
    "Zu viele falsche Anmeldungen. Versuch es in 15 Minuten noch einmal.",
  ],
  emailTaken: [
    "This email is already registered.",
    "Diese E-Mail ist schon registriert.",
  ],
  checkEmail: [
    "Check the email address and the password.",
    "Prüf die E-Mail-Adresse und das Passwort.",
  ],
  loginFirst: ["Please log in first.", "Bitte melde dich zuerst an."],
  loggedInAs: ["Logged in as {email}", "Angemeldet als {email}"],
  deleteAccount: ["Delete account", "Konto löschen"],
  deleteAccountNote: [
    "This deletes your account, your receipts and the prices on them. It can't be undone.",
    "Damit löschst du dein Konto, deine Bons und die Preise darauf. Das lässt sich nicht rückgängig machen.",
  ],
  wrongPassword: ["Wrong password.", "Das Passwort ist falsch."],

  editReceipt: ["Correct receipt", "Bon korrigieren"],
  receiptNote: [
    "Others can see the product, shop, price and date. They never see who bought it or the whole receipt.",
    "Andere sehen Produkt, Markt, Preis und Datum. Wer eingekauft hat und den ganzen Bon sieht niemand.",
  ],
  shopName: ["Shop name", "Name des Markts"],
  street: ["Street and number", "Straße und Hausnummer"],
  optional: ["Optional", "Freiwillig"],
  postcode: ["Postcode", "Postleitzahl"],
  city: ["City", "Ort"],
  items: ["Items", "Artikel"],
  addItem: ["Add another item", "Weiterer Artikel"],
  remove: ["Remove", "Entfernen"],
  kind: ["Type", "Art"],
  kindProduct: ["Product", "Produkt"],
  kindDiscount: ["Discount", "Rabatt"],
  kindDeposit: ["Deposit", "Pfand"],
  kindDepositReturn: ["Returned bottles", "Leergut"],
  kindItemReturn: ["Returned item", "Rückgabe"],
  brand: ["Brand", "Marke"],
  size: ["Pack size", "Packungsgröße"],
  unit: ["Unit", "Einheit"],
  packPrice: ["Price for one (€)", "Einzelpreis (€)"],
  quantity: ["Quantity", "Menge"],
  weighed: [
    "For loose fruit or vegetables, enter a pack size of 1 kg, the price per kg and the weight as quantity, such as 0.534.",
    "Bei losem Obst und Gemüse: Packungsgröße 1 kg, Preis pro kg und das Gewicht als Menge, zum Beispiel 0,534.",
  ],
  total: ["Total on the receipt (€)", "Summe auf dem Bon (€)"],
  itemsSum: ["Your items add up to {sum}.", "Deine Artikel ergeben {sum}."],
  save: ["Save receipt", "Bon speichern"],
  fixFields: ["Check the marked fields.", "Prüf die markierten Felder."],
  futureDate: [
    "The date can't be in the future.",
    "Das Datum darf nicht in der Zukunft liegen.",
  ],
  sumDiffers: [
    "The items add up to {sum}, but the receipt says {total}. Check the prices and discounts.",
    "Die Artikel ergeben {sum}, auf dem Bon stehen aber {total}. Prüf Preise und Rabatte.",
  ],
  noReceipts: ["You haven't added a receipt yet.", "Du hast noch keinen Bon eingetragen."],
  noReceipt: ["This receipt doesn't exist.", "Diesen Bon gibt es nicht."],
  edit: ["Correct", "Korrigieren"],
  delete: ["Delete", "Löschen"],
  deleteReceipt: [
    "Delete the receipt from {shop}, {date}?",
    "Den Bon von {shop}, {date}, löschen?",
  ],
  itemCount: ["Items: {count}", "Artikel: {count}"],
  more: ["Show more", "Mehr anzeigen"],

  offline: [
    "The server can't be reached. Try again in a minute.",
    "Der Server ist nicht erreichbar. Versuch es in einer Minute noch einmal.",
  ],
  failed: ["That didn't work. Try again.", "Das hat nicht geklappt. Versuch es noch einmal."],
  notFound: ["This page doesn't exist.", "Diese Seite gibt es nicht."],
};

function stored(key) {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

let language = stored("language") ?? (navigator.language.startsWith("de") ? "de" : "en");

export const isGerman = () => language === "de";
export const locale = () => (isGerman() ? "de-DE" : "en-IE");

export function t(key, values = {}) {
  const words = WORDS[key][isGerman() ? 1 : 0];
  return words.replace(/\{(\w+)\}/g, (_, name) => values[name]);
}

// Fills every element that has data-t, and the placeholders with data-hint.
export function translate(root = document) {
  for (const element of root.querySelectorAll("[data-t]")) {
    element.textContent = t(element.dataset.t);
  }
  for (const element of root.querySelectorAll("[data-hint]")) {
    element.placeholder = t(element.dataset.hint);
  }
  for (const element of root.querySelectorAll("[data-language]")) {
    element.hidden = element.dataset.language !== language;
  }
}

export function startPage() {
  document.documentElement.lang = language;
  translate();
  const title = document.querySelector("h1[data-t]");
  document.title = (title ? `${title.textContent} - ` : "") + "Grocery Price Tracker";
}

export function switchLanguage() {
  language = isGerman() ? "en" : "de";
  try {
    localStorage.setItem("language", language);
  } catch {
    // The choice then lasts until the page is closed.
  }
  startPage();
  document.dispatchEvent(new Event("language"));
}

// Runs now and again whenever the language changes.
export function onLanguage(draw) {
  draw();
  document.addEventListener("language", draw);
}
