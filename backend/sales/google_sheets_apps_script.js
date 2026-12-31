/**
 * Webhook Google Apps Script - Licence Pro Madagascar
 * 
 * Instructions d'installation :
 * 1. Dans Google Sheet : Extensions > Apps Script
 * 2. Remplacez tout le contenu par ce fichier
 * 3. Cliquez sur "Enregistrer" (Ctrl+S)
 * 4. Cliquez sur "Déployer" > "Gérer les déploiements"
 * 5. Cliquez sur le crayon (Modifier) sur votre déploiement actif
 * 6. Dans "Version", sélectionnez "Nouvelle version"
 * 7. Cliquez sur "Déployer"
 */

function doGet(e) {
  return jsonResponse({
    status: "ok",
    message: "Webhook Licence Pro Madagascar opérationnel !"
  });
}

function doPost(e) {
  var lock = LockService.getScriptLock();
  try {
    lock.waitLock(20000); // 20s max

    var rawData = e.postData ? e.postData.contents : "{}";
    var data = JSON.parse(rawData);
    var ss = SpreadsheetApp.getActiveSpreadsheet();

    // Supporte à la fois un objet simple ou un tableau { months: [...] }
    var items = data.months && Array.isArray(data.months) ? data.months : [data];
    var results = [];

    for (var i = 0; i < items.length; i++) {
      var it = items[i];
      var m = (it.month || getCurrentMonthName()).trim();
      var amt = Number(it.amount) || 0;
      var dStr = it.date || Utilities.formatDate(new Date(), "GMT+3", "yyyy-MM-dd");
      var desc = (it.description || "Licence Pro Madagascar").trim();

      var res = appliquerSurRevenus(ss, m, amt, dStr, desc);
      results.push({ month: m, amount: amt, status: res.status, row: res.row });
    }

    return jsonResponse({
      status: "success",
      results: results
    });
  } catch (err) {
    return jsonResponse({
      status: "error",
      message: err.toString()
    });
  } finally {
    lock.releaseLock();
  }
}

function appliquerSurRevenus(ss, nomMois, montant, dateStr, description) {
  var sheet = findSheetByName(ss, nomMois);
  if (!sheet) {
    return { status: "error", message: "Onglet introuvable : " + nomMois };
  }

  // 1. Nettoyage de l'ancienne ligne parasite sur row 17 ou colonnes de dépenses (Col E, F, G, I)
  for (var r = 3; r <= 35; r++) {
    // Si la colonne E (Dépenses) contient "licence pro"
    var valE = String(sheet.getRange(r, 5).getValue()).toLowerCase().trim();
    if (valE.indexOf("licence pro") !== -1) {
      sheet.getRange(r, 5).clearContent();
      sheet.getRange(r, 6).clearContent();
      sheet.getRange(r, 7).clearContent();
      sheet.getRange(r, 8).clearContent(); // Efface Col H (où s'était logé le montant emprunt)
      if (sheet.getLastColumn() >= 9) {
        sheet.getRange(r, 9).clearContent();
      }
    }
    // Si une ligne parasite en dehors de la table revenus (row > 10) contient "licence pro"
    if (r > 10) {
      var valC = String(sheet.getRange(r, 3).getValue()).toLowerCase().trim();
      if (valC.indexOf("licence pro") !== -1) {
        sheet.getRange(r, 1).clearContent();
        sheet.getRange(r, 2).clearContent();
        sheet.getRange(r, 3).clearContent();
      }
    }
  }

  // 2. Écriture STRICTE dans la section REVENUS :
  // Colonne A (1) : Montant (MGA)
  // Colonne B (2) : Date
  // Colonne C (3) : Description
  var COL_MONTANT = 1; // A
  var COL_DATE = 2;    // B
  var COL_DESC = 3;    // C
  var START_ROW = 3;   // Ligne 3 = première ligne de données REVENUS

  var targetRow = -1;
  // Recherche si la ligne "Licence Pro Madagascar" existe déjà entre row 3 et 10
  for (var r = START_ROW; r <= 10; r++) {
    var valC = String(sheet.getRange(r, COL_DESC).getValue()).toLowerCase().trim();
    if (valC.indexOf("licence pro") !== -1) {
      targetRow = r;
      break;
    }
  }

  // Si non trouvée, première ligne libre sous REVENUS
  if (targetRow === -1) {
    for (var r = START_ROW; r <= 10; r++) {
      var valC = String(sheet.getRange(r, COL_DESC).getValue()).trim();
      var valA = sheet.getRange(r, COL_MONTANT).getValue();
      if (valC === "" && (valA === "" || valA === 0)) {
        targetRow = r;
        break;
      }
    }
  }

  if (targetRow === -1) {
    targetRow = START_ROW;
  }

  sheet.getRange(targetRow, COL_MONTANT).setValue(montant);
  sheet.getRange(targetRow, COL_DATE).setValue(dateStr);
  sheet.getRange(targetRow, COL_DESC).setValue(description);

  return { status: "success", row: targetRow };
}

function lancerTestDirect() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  appliquerSurRevenus(ss, "October 2026", 338000.00, "2026-10-14", "Licence Pro Madagascar");
}

function findSheetByName(ss, targetName) {
  var exact = ss.getSheetByName(targetName);
  if (exact) return exact;
  var lower = targetName.toLowerCase().trim();
  var sheets = ss.getSheets();
  for (var i = 0; i < sheets.length; i++) {
    if (sheets[i].getName().toLowerCase().trim() === lower) return sheets[i];
  }
  return null;
}

function getCurrentMonthName() {
  var months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  var d = new Date();
  return months[d.getMonth()] + " " + d.getFullYear();
}

function jsonResponse(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}
