document.addEventListener('DOMContentLoaded', function () {
  function getCsrfToken() {
    var meta = document.querySelector('meta[name="csrf-token"]');
    if (meta && meta.content) return meta.content;
    var match = document.cookie.match(/csrftoken=([^;]+)/);
    return match ? match[1] : '';
  }

  var csrf = getCsrfToken();

  function showToast(message, ok) {
    if (!message) return;
    // Remove any existing toast
    var existing = document.querySelectorAll('.toast-msg');
    existing.forEach(function (t) { t.remove(); });

    var t = document.createElement('div');
    t.className = 'toast-msg' + (ok ? '' : ' error');
    
    var icon = document.createElement('i');
    icon.className = ok ? 'bi bi-check-circle-fill me-2 text-success' : 'bi bi-exclamation-triangle-fill me-2 text-danger';
    t.appendChild(icon);

    var text = document.createElement('span');
    text.textContent = message;
    t.appendChild(text);

    document.body.appendChild(t);
    requestAnimationFrame(function () { t.classList.add('show'); });
    setTimeout(function () {
      t.classList.remove('show');
      setTimeout(function () { t.remove(); }, 300);
    }, 2800);
  }

  function updateBadge(count) {
    var badge = document.getElementById('cartBadge');
    if (!badge) return;
    badge.textContent = count;
    badge.classList.toggle('zero', count === 0);
  }

  // Expose globally for page-level scripts
  window.showToast = showToast;
  window.updateBadge = updateBadge;

  function updateWishBadge(delta) {
    var badge = document.getElementById('wishBadge');
    if (!badge) return;
    var current = parseInt(badge.textContent, 10) || 0;
    var next = Math.max(0, current + delta);
    badge.textContent = next;
    badge.classList.toggle('zero', next === 0);
  }

  // 1. Favourite / Wishlist Toggle (Event Delegation - works on all dynamic & static elements)
  document.addEventListener('click', function (e) {
    var btn = e.target.closest('[data-fav]');
    if (!btn) return;
    e.preventDefault();
    e.stopPropagation();

    var favUrl = btn.getAttribute('data-fav');
    if (!favUrl) return;

    fetch(favUrl, {
      method: 'POST',
      headers: { 
        'X-CSRFToken': getCsrfToken(), 
        'X-Requested-With': 'XMLHttpRequest' 
      }
    })
      .then(function (r) { 
        if (r.status === 403) {
          showToast('Staff/Admin accounts cannot use Wishlist.', false);
          return null;
        }
        return r.json(); 
      })
      .then(function (data) {
        if (!data) return;
        btn.classList.toggle('active', data.favourited);
        var icon = btn.querySelector('i');
        if (icon) {
          icon.className = data.favourited ? 'bi bi-heart-fill text-danger' : 'bi bi-heart';
        }
        var label = btn.querySelector('.fav-label');
        if (label) {
          label.textContent = data.favourited ? 'Saved to Wishlist' : 'Add to Wishlist';
        }
        updateWishBadge(data.favourited ? 1 : -1);
        showToast(data.favourited ? 'Item added to your Wishlist!' : 'Item removed from Wishlist', true);
        if (!data.favourited && btn.dataset.remove) {
          var item = btn.closest('.fav-item');
          if (item) item.remove();
        }
      })
      .catch(function () { 
        window.location.reload(); 
      });
  });

  // 2. Add To Cart (Event Delegation - works on cards, quick view, etc.)
  document.addEventListener('click', function (e) {
    var btn = e.target.closest('[data-cart]');
    if (!btn) return;
    e.preventDefault();
    e.stopPropagation();

    var cartUrl = btn.getAttribute('data-cart');
    if (!cartUrl) return;

    var size = btn.getAttribute('data-size') || '';

    var formData = new FormData();
    if (size) {
      formData.append('size', size);
    }

    fetch(cartUrl, {
      method: 'POST',
      headers: { 
        'X-CSRFToken': getCsrfToken(), 
        'X-Requested-With': 'XMLHttpRequest' 
      },
      body: formData
    })
      .then(function (r) { return r.json(); })
      .then(function (data) {
        if (data.ok) {
          showToast(data.message, true);
          if (typeof data.count === 'number') updateBadge(data.count);
        } else {
          showToast(data.message, false);
          // If size is required, navigate to product detail so customer can pick size
          var detailUrl = btn.getAttribute('data-detail-url') || btn.closest('.product-card')?.querySelector('.product-img-link')?.href;
          if (detailUrl && data.message && data.message.toLowerCase().includes('size')) {
            setTimeout(function() {
              window.location.href = detailUrl;
            }, 600);
          }
        }
      })
      .catch(function () { 
        window.location.reload(); 
      });
  });

  // 3. Cart Page: Auto submit on quantity change
  document.querySelectorAll('.qty-form input').forEach(function (input) {
    input.addEventListener('change', function () { 
      input.form.submit(); 
    });
  });

  // 4. Buy Now: Live Total calculation
  var qty = document.getElementById('id_quantity');
  var totalEl = document.getElementById('orderTotal');
  if (qty && totalEl) {
    var price = parseFloat(totalEl.dataset.price) || 0;
    var update = function () {
      var q = parseInt(qty.value, 10) || 1;
      totalEl.textContent = '₹' + (price * q).toFixed(2);
    };
    qty.addEventListener('input', update);
    update();
  }

  // ==========================================
  // 5. UNIVERSAL PRODUCT IMAGE ZOOM SYSTEM
  // ==========================================
  var zoomModalEl = document.getElementById('productZoomModal');
  var zoomModal = null;
  if (zoomModalEl && typeof bootstrap !== 'undefined' && bootstrap.Modal) {
    zoomModal = new bootstrap.Modal(zoomModalEl);
  }

  var zoomImg = document.getElementById('productZoomImg');
  var zoomTitle = document.getElementById('productZoomTitle');
  var zoomCanvas = document.getElementById('zoomCanvasContainer');
  var zoomInBtn = document.getElementById('zoomInBtn');
  var zoomOutBtn = document.getElementById('zoomOutBtn');
  var zoomDisplay = document.getElementById('zoomLevelDisplay');
  var zoomPrevBtn = document.getElementById('zoomPrevBtn');
  var zoomNextBtn = document.getElementById('zoomNextBtn');

  var currentZoom = 1.0;
  var minZoom = 1.0;
  var maxZoom = 4.0;
  var currentPanX = 0;
  var currentPanY = 0;
  var isPanning = false;
  var startPanX = 0;
  var startPanY = 0;
  var activeGalleryImages = [];
  var activeGalleryIndex = 0;

  function updateZoomTransform() {
    if (!zoomImg) return;
    if (currentZoom <= 1.0) {
      currentZoom = 1.0;
      currentPanX = 0;
      currentPanY = 0;
      zoomImg.style.cursor = 'zoom-in';
      if (zoomCanvas) zoomCanvas.style.cursor = 'default';
    } else {
      zoomImg.style.cursor = isPanning ? 'grabbing' : 'grab';
      if (zoomCanvas) zoomCanvas.style.cursor = isPanning ? 'grabbing' : 'grab';
    }
    zoomImg.style.transform = 'translate(' + currentPanX + 'px, ' + currentPanY + 'px) scale(' + currentZoom + ')';
    if (zoomDisplay) {
      zoomDisplay.textContent = Math.round(currentZoom * 100) + '%';
    }
  }

  function setZoom(val, animate) {
    currentZoom = Math.min(Math.max(val, minZoom), maxZoom);
    if (animate && zoomImg) {
      zoomImg.style.transition = 'transform 0.25s cubic-bezier(0.2, 0.8, 0.2, 1)';
      setTimeout(function() { if (zoomImg) zoomImg.style.transition = 'transform 0.05s ease-out'; }, 260);
    }
    updateZoomTransform();
  }

  function showGalleryImage(index) {
    if (!activeGalleryImages || activeGalleryImages.length === 0) return;
    if (index < 0) index = activeGalleryImages.length - 1;
    if (index >= activeGalleryImages.length) index = 0;
    activeGalleryIndex = index;
    zoomImg = zoomImg || document.getElementById('productZoomImg');
    if (zoomImg) {
      zoomImg.src = activeGalleryImages[activeGalleryIndex];
      setZoom(1.0, true);
    }
  }

  function openProductZoom(images, startIndex, title) {
    if (!zoomModalEl) {
      zoomModalEl = document.getElementById('productZoomModal');
    }
    if (!zoomModalEl) return;
    
    // Always retrieve or create Bootstrap Modal safely
    if (typeof bootstrap !== 'undefined' && bootstrap.Modal) {
      try {
        zoomModal = bootstrap.Modal.getOrCreateInstance(zoomModalEl);
      } catch (err) {
        zoomModal = new bootstrap.Modal(zoomModalEl);
      }
    }

    // Re-bind DOM elements if needed
    zoomImg = zoomImg || document.getElementById('productZoomImg');
    zoomTitle = zoomTitle || document.getElementById('productZoomTitle');
    zoomCanvas = zoomCanvas || document.getElementById('zoomCanvasContainer');
    zoomInBtn = zoomInBtn || document.getElementById('zoomInBtn');
    zoomOutBtn = zoomOutBtn || document.getElementById('zoomOutBtn');
    zoomDisplay = zoomDisplay || document.getElementById('zoomLevelDisplay');
    zoomPrevBtn = zoomPrevBtn || document.getElementById('zoomPrevBtn');
    zoomNextBtn = zoomNextBtn || document.getElementById('zoomNextBtn');

    if (typeof images === 'string') {
      activeGalleryImages = [images];
    } else if (Array.isArray(images) && images.length > 0) {
      activeGalleryImages = images;
    } else {
      activeGalleryImages = [];
    }

    startIndex = startIndex || 0;
    if (activeGalleryImages.length > 1) {
      if (zoomPrevBtn) zoomPrevBtn.classList.remove('d-none');
      if (zoomNextBtn) zoomNextBtn.classList.remove('d-none');
    } else {
      if (zoomPrevBtn) zoomPrevBtn.classList.add('d-none');
      if (zoomNextBtn) zoomNextBtn.classList.add('d-none');
    }

    if (zoomTitle) {
      zoomTitle.textContent = title || 'Product Detail View';
    }

    showGalleryImage(startIndex);
    if (zoomModal) {
      zoomModal.show();
    }
  }
  window.openProductZoom = openProductZoom;

  if (zoomInBtn) {
    zoomInBtn.addEventListener('click', function(e) {
      e.preventDefault();
      setZoom(currentZoom + 0.5, true);
    });
  }
  if (zoomOutBtn) {
    zoomOutBtn.addEventListener('click', function(e) {
      e.preventDefault();
      setZoom(currentZoom - 0.5, true);
    });
  }
  if (zoomDisplay) {
    zoomDisplay.addEventListener('click', function(e) {
      e.preventDefault();
      setZoom(1.0, true);
    });
  }
  if (zoomPrevBtn) {
    zoomPrevBtn.addEventListener('click', function(e) {
      e.preventDefault();
      showGalleryImage(activeGalleryIndex - 1);
    });
  }
  if (zoomNextBtn) {
    zoomNextBtn.addEventListener('click', function(e) {
      e.preventDefault();
      showGalleryImage(activeGalleryIndex + 1);
    });
  }

  if (zoomCanvas) {
    // Mouse wheel zoom inside zoom canvas
    zoomCanvas.addEventListener('wheel', function(e) {
      e.preventDefault();
      var delta = e.deltaY < 0 ? 0.3 : -0.3;
      setZoom(currentZoom + delta, false);
    }, { passive: false });

    // Double click to toggle zoom
    zoomCanvas.addEventListener('dblclick', function(e) {
      e.preventDefault();
      if (currentZoom > 1.2) {
        setZoom(1.0, true);
      } else {
        setZoom(2.5, true);
      }
    });

    // Mouse drag to pan
    zoomCanvas.addEventListener('mousedown', function(e) {
      if (currentZoom <= 1.0) return;
      isPanning = true;
      startPanX = e.clientX - currentPanX;
      startPanY = e.clientY - currentPanY;
      zoomCanvas.style.cursor = 'grabbing';
      if (zoomImg) zoomImg.style.cursor = 'grabbing';
    });

    window.addEventListener('mousemove', function(e) {
      if (!isPanning) return;
      currentPanX = e.clientX - startPanX;
      currentPanY = e.clientY - startPanY;
      updateZoomTransform();
    });

    window.addEventListener('mouseup', function() {
      if (isPanning) {
        isPanning = false;
        if (zoomCanvas) zoomCanvas.style.cursor = currentZoom > 1.0 ? 'grab' : 'default';
        if (zoomImg) zoomImg.style.cursor = currentZoom > 1.0 ? 'grab' : 'zoom-in';
      }
    });

    // Touch drag & Pinch-to-zoom for mobile
    var initialTouchDistance = null;
    var initialTouchZoom = 1.0;

    zoomCanvas.addEventListener('touchstart', function(e) {
      if (e.touches.length === 2) {
        var dx = e.touches[0].clientX - e.touches[1].clientX;
        var dy = e.touches[0].clientY - e.touches[1].clientY;
        initialTouchDistance = Math.hypot(dx, dy);
        initialTouchZoom = currentZoom;
      } else if (e.touches.length === 1 && currentZoom > 1.0) {
        isPanning = true;
        startPanX = e.touches[0].clientX - currentPanX;
        startPanY = e.touches[0].clientY - currentPanY;
      }
    }, { passive: true });

    zoomCanvas.addEventListener('touchmove', function(e) {
      if (e.touches.length === 2 && initialTouchDistance) {
        var dx = e.touches[0].clientX - e.touches[1].clientX;
        var dy = e.touches[0].clientY - e.touches[1].clientY;
        var newDist = Math.hypot(dx, dy);
        var factor = newDist / initialTouchDistance;
        setZoom(initialTouchZoom * factor, false);
      } else if (e.touches.length === 1 && isPanning) {
        currentPanX = e.touches[0].clientX - startPanX;
        currentPanY = e.touches[0].clientY - startPanY;
        updateZoomTransform();
      }
    }, { passive: true });

    zoomCanvas.addEventListener('touchend', function(e) {
      if (e.touches.length < 2) {
        initialTouchDistance = null;
      }
      if (e.touches.length === 0) {
        isPanning = false;
      }
    });
  }

  // Keyboard navigation inside zoom modal
  window.addEventListener('keydown', function(e) {
    if (!zoomModalEl || !zoomModalEl.classList.contains('show')) return;
    if (e.key === 'ArrowLeft') {
      showGalleryImage(activeGalleryIndex - 1);
    } else if (e.key === 'ArrowRight') {
      showGalleryImage(activeGalleryIndex + 1);
    } else if (e.key === '+' || e.key === '=') {
      setZoom(currentZoom + 0.5, true);
    } else if (e.key === '-' || e.key === '_') {
      setZoom(currentZoom - 0.5, true);
    } else if (e.key === '0') {
      setZoom(1.0, true);
    }
  });

  // Global click delegate for [data-zoom-img] (Works on cards everywhere)
  document.addEventListener('click', function(e) {
    var trigger = e.target.closest('[data-zoom-img]');
    if (!trigger) return;
    e.preventDefault();
    e.stopPropagation();
    var imgUrl = trigger.getAttribute('data-zoom-img');
    var galleryRaw = trigger.getAttribute('data-zoom-gallery');
    var title = trigger.getAttribute('data-zoom-title') || 'Product View';
    var images = [];
    if (galleryRaw) {
      images = galleryRaw.split(',').map(function(s) { return s.trim(); }).filter(function(s) { return s.length > 0; });
    }
    if (images.length === 0 && imgUrl) {
      images = [imgUrl];
    }
    if (images.length > 0) {
      openProductZoom(images, 0, title);
    }
  });
});
