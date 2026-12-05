document.addEventListener('DOMContentLoaded', function () {
  var input = document.getElementById('id_image');
  var box = document.getElementById('imagePreviewBox');
  var sku = document.getElementById('id_sku');

  // Preview uploaded image
  if (input && box) {
    input.addEventListener('change', function () {
      var file = input.files && input.files[0];
      if (!file) return;
      var url = URL.createObjectURL(file);
      box.innerHTML = '<img src="' + url + '" alt="Product Image Preview" class="uploaded-img-preview">';
    });
  }

  // Preview multiple additional images
  var addInput = document.getElementById('additionalImagesInput');
  var addPreviewContainer = document.getElementById('additionalPreviewContainer');
  if (addInput && addPreviewContainer) {
    addInput.addEventListener('change', function () {
      addPreviewContainer.innerHTML = '';
      if (addInput.files && addInput.files.length > 0) {
        addPreviewContainer.style.removeProperty('display');
        addPreviewContainer.style.display = 'flex';
        Array.from(addInput.files).forEach(function (file, idx) {
          var url = URL.createObjectURL(file);
          var div = document.createElement('div');
          div.className = 'border rounded p-1 bg-white text-center';
          div.style.width = '70px';
          div.innerHTML = '<img src="' + url + '" alt="New slide ' + (idx + 1) + '" style="width: 60px; height: 60px; object-fit: cover; border-radius: 4px;"><div class="small text-muted mt-1" style="font-size: 10px;">#' + (idx + 1) + '</div>';
          addPreviewContainer.appendChild(div);
        });
      } else {
        addPreviewContainer.style.display = 'none';
      }
    });
  }

  // Auto-uppercase SKU product code
  if (sku) {
    sku.addEventListener('input', function () {
      var pos = sku.selectionStart;
      sku.value = sku.value.toUpperCase();
      sku.setSelectionRange(pos, pos);
    });
  }

  // Live Price and Strike-through MRP Preview for Admin
  var priceInput = document.getElementById('id_price');
  var mrpInput = document.getElementById('id_mrp');
  var previewPrice = document.getElementById('previewPriceVal');
  var previewMrp = document.getElementById('previewMrpVal');
  var previewBadge = document.getElementById('previewDiscountBadge');
  var previewSaveAmt = document.getElementById('previewSaveAmount');
  var previewSavePct = document.getElementById('previewSavePercent');

  function updatePricePreview() {
    var price = parseFloat(priceInput ? priceInput.value : 0) || 0;
    var mrp = parseFloat(mrpInput ? mrpInput.value : 0) || 0;

    if (previewPrice) {
      previewPrice.textContent = '₹' + (price > 0 ? price.toFixed(2) : '0.00');
    }

    if (mrp > price && price > 0) {
      var saveAmt = mrp - price;
      var savePct = Math.round((saveAmt / mrp) * 100);
      if (previewMrp) {
        previewMrp.textContent = '₹' + mrp.toFixed(2);
        previewMrp.style.display = 'inline';
      }
      if (previewBadge) {
        previewBadge.style.display = 'inline-block';
        if (previewSaveAmt) previewSaveAmt.textContent = Math.round(saveAmt);
        if (previewSavePct) previewSavePct.textContent = savePct;
      }
    } else {
      if (previewMrp) {
        previewMrp.style.display = 'none';
      }
      if (previewBadge) {
        previewBadge.style.display = 'none';
      }
    }
  }

  if (priceInput) priceInput.addEventListener('input', updatePricePreview);
  if (mrpInput) mrpInput.addEventListener('input', updatePricePreview);
  updatePricePreview();

  // ==================== 2-WAY COLOR NAME & CODE AUTO-SYNC ====================
  var FASHION_COLOR_MAP = [
    { name: "Black", hex: "#000000", rgb: [0, 0, 0] },
    { name: "Jet Black", hex: "#0a0a0a", rgb: [10, 10, 10] },
    { name: "Charcoal Grey", hex: "#36454f", rgb: [54, 69, 79] },
    { name: "Grey", hex: "#808080", rgb: [128, 128, 128] },
    { name: "Silver", hex: "#c0c0c0", rgb: [192, 192, 192] },
    { name: "White", hex: "#ffffff", rgb: [255, 255, 255] },
    { name: "Off White", hex: "#faf9f6", rgb: [250, 249, 246] },
    { name: "Ivory", hex: "#fffff0", rgb: [255, 255, 240] },
    { name: "Cream", hex: "#fffdd0", rgb: [255, 253, 208] },
    { name: "Beige", hex: "#f5f5dc", rgb: [245, 245, 220] },
    { name: "Red", hex: "#ff0000", rgb: [255, 0, 0] },
    { name: "Crimson", hex: "#dc143c", rgb: [220, 20, 60] },
    { name: "Cherry Red", hex: "#d2042d", rgb: [210, 4, 45] },
    { name: "Wine Red", hex: "#722f37", rgb: [114, 47, 55] },
    { name: "Maroon", hex: "#800000", rgb: [128, 0, 0] },
    { name: "Burgundy", hex: "#800020", rgb: [128, 0, 32] },
    { name: "Ruby Red", hex: "#9b111e", rgb: [155, 17, 30] },
    { name: "Pink", hex: "#ffc0cb", rgb: [255, 192, 203] },
    { name: "Hot Pink", hex: "#ff69b4", rgb: [255, 105, 180] },
    { name: "Baby Pink", hex: "#f4c2c2", rgb: [244, 194, 194] },
    { name: "Rose Pink", hex: "#ff66cc", rgb: [255, 102, 204] },
    { name: "Blush Pink", hex: "#fe828c", rgb: [254, 130, 140] },
    { name: "Magenta", hex: "#ff00ff", rgb: [255, 0, 255] },
    { name: "Peach", hex: "#ffe5b4", rgb: [255, 229, 180] },
    { name: "Coral", hex: "#ff7f50", rgb: [255, 127, 80] },
    { name: "Orange", hex: "#ffa500", rgb: [255, 165, 0] },
    { name: "Rust", hex: "#b7410e", rgb: [183, 65, 14] },
    { name: "Terracotta", hex: "#e2725b", rgb: [226, 114, 91] },
    { name: "Yellow", hex: "#ffff00", rgb: [255, 255, 0] },
    { name: "Lemon Yellow", hex: "#fff44f", rgb: [255, 244, 79] },
    { name: "Mustard", hex: "#ffdb58", rgb: [255, 219, 88] },
    { name: "Gold", hex: "#ffd700", rgb: [255, 215, 0] },
    { name: "Green", hex: "#008000", rgb: [0, 128, 0] },
    { name: "Emerald Green", hex: "#50c878", rgb: [80, 200, 120] },
    { name: "Dark Green", hex: "#006400", rgb: [0, 100, 0] },
    { name: "Bottle Green", hex: "#004225", rgb: [0, 66, 37] },
    { name: "Olive Green", hex: "#808000", rgb: [128, 128, 0] },
    { name: "Mint Green", hex: "#98ff98", rgb: [152, 255, 152] },
    { name: "Sage Green", hex: "#9caf88", rgb: [156, 175, 136] },
    { name: "Pista Green", hex: "#93c572", rgb: [147, 197, 114] },
    { name: "Teal", hex: "#008080", rgb: [0, 128, 128] },
    { name: "Sea Green", hex: "#2e8b57", rgb: [46, 139, 87] },
    { name: "Nyra Green", hex: "#0f3834", rgb: [15, 56, 52] },
    { name: "Blue", hex: "#0000ff", rgb: [0, 0, 255] },
    { name: "Royal Blue", hex: "#4169e1", rgb: [65, 105, 225] },
    { name: "Navy Blue", hex: "#000080", rgb: [0, 0, 128] },
    { name: "Sky Blue", hex: "#87ceeb", rgb: [135, 206, 235] },
    { name: "Powder Blue", hex: "#b0e0e6", rgb: [176, 224, 230] },
    { name: "Indigo", hex: "#4b0082", rgb: [75, 0, 130] },
    { name: "Turquoise", hex: "#40e0d0", rgb: [64, 224, 208] },
    { name: "Cyan", hex: "#00ffff", rgb: [0, 255, 255] },
    { name: "Purple", hex: "#800080", rgb: [128, 0, 128] },
    { name: "Violet", hex: "#8f00ff", rgb: [143, 0, 255] },
    { name: "Lavender", hex: "#e6e6fa", rgb: [230, 230, 250] },
    { name: "Lilac", hex: "#c8a2c8", rgb: [200, 162, 200] },
    { name: "Plum", hex: "#8e4585", rgb: [142, 69, 133] },
    { name: "Mauve", hex: "#e0b0ff", rgb: [224, 176, 255] },
    { name: "Brown", hex: "#a52a2a", rgb: [165, 42, 42] },
    { name: "Coffee Brown", hex: "#6f4e37", rgb: [111, 78, 55] },
    { name: "Chocolate Brown", hex: "#7b3f00", rgb: [123, 63, 0] },
    { name: "Tan", hex: "#d2b48c", rgb: [210, 180, 140] },
    { name: "Khaki", hex: "#c3b091", rgb: [195, 176, 145] }
  ];

  function hexToRgb(hex) {
    if (!hex) return null;
    hex = hex.replace(/^#/, '').trim();
    if (hex.length === 3) {
      hex = hex.split('').map(function(c) { return c + c; }).join('');
    }
    if (hex.length !== 6) return null;
    var num = parseInt(hex, 16);
    if (isNaN(num)) return null;
    return [(num >> 16) & 255, (num >> 8) & 255, num & 255];
  }

  function rgbToHex(r, g, b) {
    return '#' + ((1 << 24) + (r << 16) + (g << 8) + b).toString(16).slice(1);
  }

  function findClosestColorName(hex) {
    var rgb = hexToRgb(hex);
    if (!rgb) return null;
    var minDistance = Infinity;
    var closestName = null;
    for (var i = 0; i < FASHION_COLOR_MAP.length; i++) {
      var c = FASHION_COLOR_MAP[i];
      var dr = rgb[0] - c.rgb[0];
      var dg = rgb[1] - c.rgb[1];
      var db = rgb[2] - c.rgb[2];
      var dist = dr * dr + dg * dg + db * db;
      if (dist < minDistance) {
        minDistance = dist;
        closestName = c.name;
      }
    }
    return closestName;
  }

  function findHexByColorName(name) {
    if (!name) return null;
    var clean = name.trim().toLowerCase();
    if (!clean) return null;

    // 1. Exact match
    for (var i = 0; i < FASHION_COLOR_MAP.length; i++) {
      if (FASHION_COLOR_MAP[i].name.toLowerCase() === clean) {
        return FASHION_COLOR_MAP[i].hex;
      }
    }

    // 2. StartsWith match (e.g. "wine" -> "Wine Red", "navy" -> "Navy Blue")
    for (var j = 0; j < FASHION_COLOR_MAP.length; j++) {
      var fn = FASHION_COLOR_MAP[j].name.toLowerCase();
      if (fn.startsWith(clean)) {
        return FASHION_COLOR_MAP[j].hex;
      }
    }

    // 3. Contains / substring match
    for (var k = 0; k < FASHION_COLOR_MAP.length; k++) {
      var cn = FASHION_COLOR_MAP[k].name.toLowerCase();
      if (cn.indexOf(clean) !== -1 || clean.indexOf(cn) !== -1) {
        return FASHION_COLOR_MAP[k].hex;
      }
    }

    // 4. CSS Color name fallback
    try {
      var d = document.createElement('div');
      d.style.color = clean;
      if (d.style.color) {
        document.body.appendChild(d);
        var computed = window.getComputedStyle(d).color;
        document.body.removeChild(d);
        var m = computed.match(/\d+/g);
        if (m && m.length >= 3) {
          return rgbToHex(parseInt(m[0]), parseInt(m[1]), parseInt(m[2]));
        }
      }
    } catch (e) {}

    return null;
  }

  function initColorRowSync(row) {
    var nameInput = row.querySelector('.color-name-input') || row.querySelector('input[name$="-name"]');
    var hexInput = row.querySelector('.color-hex-input') || row.querySelector('input[name$="-color_code"]');
    var picker = row.querySelector('.color-picker-swatch') || row.querySelector('input[type="color"]');

    if (!nameInput || !hexInput || !picker) return;

    var isSyncing = false;

    // 1. When color swatch / picker is chosen -> automatically fill hex & color name
    function onPickerChange() {
      if (isSyncing) return;
      isSyncing = true;
      var hex = picker.value;
      hexInput.value = hex.toUpperCase();
      var colorName = findClosestColorName(hex);
      if (colorName) {
        nameInput.value = colorName;
      }
      isSyncing = false;
    }
    picker.addEventListener('input', onPickerChange);
    picker.addEventListener('change', onPickerChange);

    // 2. When hex code is typed -> update picker & automatically fill color name
    function onHexChange() {
      if (isSyncing) return;
      var raw = hexInput.value.trim();
      if (!raw) return;
      if (!raw.startsWith('#')) {
        raw = '#' + raw;
      }
      var rgb = hexToRgb(raw);
      if (rgb) {
        isSyncing = true;
        var validHex = rgbToHex(rgb[0], rgb[1], rgb[2]);
        picker.value = validHex;
        var colorName = findClosestColorName(validHex);
        if (colorName) {
          nameInput.value = colorName;
        }
        isSyncing = false;
      }
    }
    hexInput.addEventListener('input', onHexChange);
    hexInput.addEventListener('change', onHexChange);

    // 3. When color name is chosen/typed -> find hex & automatically fill color code & picker
    function onNameChange() {
      if (isSyncing) return;
      var nameVal = nameInput.value.trim();
      if (!nameVal) return;
      var matchedHex = findHexByColorName(nameVal);
      if (matchedHex) {
        isSyncing = true;
        hexInput.value = matchedHex.toUpperCase();
        picker.value = matchedHex;
        isSyncing = false;
      }
    }
    nameInput.addEventListener('input', onNameChange);
    nameInput.addEventListener('change', onNameChange);
  }

  // Initialize all existing color rows
  var colorRows = document.querySelectorAll('.color-form-row, table tr:has(.color-hex-input), table tr:has(input[type="color"])');
  if (colorRows && colorRows.length > 0) {
    colorRows.forEach(function (row) {
      initColorRowSync(row);
    });
  } else {
    // Fallback search
    var hexInputs = document.querySelectorAll('.color-hex-input');
    hexInputs.forEach(function (hexInp) {
      var tr = hexInp.closest('tr');
      if (tr) initColorRowSync(tr);
    });
  }
});
