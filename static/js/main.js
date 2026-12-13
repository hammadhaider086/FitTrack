// =====================================================================
// FitTrack JavaScript: small helpers that run in the browser
// =====================================================================


// ---------- 1. Light theme, mobile navigation and dismissible notices ----------
const root = document.documentElement;

function applyUnitPreference(units) {
    const selectedUnits = units === 'imperial' ? 'imperial' : 'metric';
    root.dataset.unitsPreference = selectedUnits;
    localStorage.setItem('fittrack-units', selectedUnits);
    const unitsSelect = document.querySelector('[data-units-preference]');
    if (unitsSelect) {
        unitsSelect.value = selectedUnits;
    }
}

applyUnitPreference(localStorage.getItem('fittrack-units'));
const unitsPreferenceSelect = document.querySelector('[data-units-preference]');
if (unitsPreferenceSelect) {
    unitsPreferenceSelect.addEventListener('change', function () {
        applyUnitPreference(unitsPreferenceSelect.value);
    });
}

const navToggle = document.getElementById('nav-toggle');
const navMenu = document.getElementById('nav-menu');

if (navToggle && navMenu) {
    navToggle.addEventListener('click', function () {
        const isOpen = navMenu.classList.toggle('open');
        navToggle.setAttribute('aria-expanded', isOpen);
        navToggle.setAttribute('aria-label', isOpen ? 'Close navigation' : 'Open navigation');
    });
}

if (navMenu && navToggle) {
    navMenu.querySelectorAll('a').forEach(function (link) {
        link.addEventListener('click', function () {
            navMenu.classList.remove('open');
            navToggle.setAttribute('aria-expanded', 'false');
            navToggle.setAttribute('aria-label', 'Open navigation');
        });
    });
}

document.querySelectorAll('.alert-close').forEach(function (button) {
    button.addEventListener('click', function () {
        button.closest('.alert').remove();
    });
});

document.querySelectorAll('[data-confirm]').forEach(function (form) {
    form.addEventListener('submit', function (event) {
        if (!window.confirm(form.dataset.confirm)) {
            event.preventDefault();
        }
    });
});


// ---------- 2. Live BMI demo on the home page ----------
// Same formula and categories as calculate_bmi() and get_bmi_category() in tracker/utils.py
const heightInput = document.getElementById('demo-height');

// Only run this part on pages that have the demo (the home page)
if (heightInput) {
    const weightInput = document.getElementById('demo-weight');
    const heightUnit = document.getElementById('demo-height-unit');
    const weightUnit = document.getElementById('demo-weight-unit');
    const heightCmControl = document.getElementById('demo-height-cm-control');
    const heightImperialControl = document.getElementById('demo-height-imperial-control');
    const heightFeetInput = document.getElementById('demo-height-feet');
    const heightInchesInput = document.getElementById('demo-height-inches');
    const weightLabel = document.getElementById('demo-weight-label');
    const statusElement = document.getElementById('demo-status');
    const bmiElement = document.getElementById('demo-bmi');
    const categoryElement = document.getElementById('demo-category');
    const markerElement = document.getElementById('demo-marker');

    function numberFrom(input) {
        if (input.value.trim() === '') {
            return null;
        }
        const value = Number(input.value);
        return Number.isFinite(value) ? value : null;
    }

    function heightInCm(unit) {
        if (unit === 'cm') {
            return numberFrom(heightInput);
        }
        const feet = numberFrom(heightFeetInput);
        const inches = numberFrom(heightInchesInput);
        if (feet === null || inches === null) {
            return null;
        }
        return (feet * 12 + inches) * 2.54;
    }

    function weightInKg(unit) {
        const weight = numberFrom(weightInput);
        if (weight === null) {
            return null;
        }
        return unit === 'lb' ? weight * 0.45359237 : weight;
    }

    function rounded(value, places) {
        const factor = 10 ** places;
        return Math.round(value * factor) / factor;
    }

    function setInvalid(input, invalid) {
        if (invalid) {
            input.setAttribute('aria-invalid', 'true');
        } else {
            input.removeAttribute('aria-invalid');
        }
    }

    function updateDemo() {
        const heightCm = heightInCm(heightUnit.value);
        const weightKg = weightInKg(weightUnit.value);
        const heightValid = heightCm !== null && heightCm >= 50 && heightCm <= 250;
        const weightValid = weightKg !== null && weightKg >= 20 && weightKg <= 300;

        setInvalid(heightInput, heightUnit.value === 'cm' && !heightValid);
        setInvalid(heightFeetInput, heightUnit.value === 'imperial' && !heightValid);
        setInvalid(heightInchesInput, heightUnit.value === 'imperial' && !heightValid);
        setInvalid(weightInput, !weightValid);

        if (!heightValid || !weightValid) {
            bmiElement.textContent = '—';
            categoryElement.textContent = 'Check inputs';
            categoryElement.className = 'badge badge-neutral';
            markerElement.style.left = '0%';
            statusElement.textContent = !heightValid
                ? 'Enter a height between 50 and 250 cm.'
                : 'Enter a weight between 20 and 300 kg.';
            return;
        }

        const heightM = heightCm / 100;
        const bmi = weightKg / (heightM * heightM);

        // Choose the category name and its badge colour
        let category = 'Obese';
        let badge = 'badge-obese';
        if (bmi < 18.5) {
            category = 'Underweight';
            badge = 'badge-underweight';
        } else if (bmi < 25) {
            category = 'Normal';
            badge = 'badge-normal';
        } else if (bmi < 30) {
            category = 'Overweight';
            badge = 'badge-overweight';
        }

        // Show the results on the page
        bmiElement.textContent = bmi.toFixed(1);
        categoryElement.textContent = category;
        categoryElement.className = 'badge ' + badge;

        // Move the marker: the scale goes from BMI 15 (0%) to BMI 40 (100%)
        let percent = (bmi - 15) / 25 * 100;
        if (percent < 0) { percent = 0; }
        if (percent > 100) { percent = 100; }
        markerElement.style.left = percent + '%';
        statusElement.textContent = 'A simple first step toward a plan made for you.';
    }

    if (root.dataset.unitsPreference === 'imperial') {
        heightUnit.value = 'imperial';
        weightUnit.value = 'lb';
    }
    heightUnit.dataset.currentUnit = 'cm';
    weightUnit.dataset.currentUnit = 'kg';
    heightUnit.addEventListener('change', function () {
        const currentHeightCm = heightInCm(heightUnit.dataset.currentUnit);

        if (heightUnit.value === 'imperial') {
            if (currentHeightCm !== null) {
                const totalInches = rounded(currentHeightCm / 2.54, 1);
                let feet = Math.floor(totalInches / 12);
                let inches = rounded(totalInches - feet * 12, 1);
                if (inches >= 12) {
                    feet += 1;
                    inches = 0;
                }
                heightFeetInput.value = feet;
                heightInchesInput.value = inches;
            } else {
                heightFeetInput.value = '';
                heightInchesInput.value = '';
            }
            heightInput.min = '';
            heightInput.max = '';
        } else {
            if (currentHeightCm !== null) {
                heightInput.value = rounded(currentHeightCm, 1);
            } else {
                heightInput.value = '';
            }
            heightInput.min = '50';
            heightInput.max = '250';
        }

        heightCmControl.hidden = heightUnit.value !== 'cm';
        heightImperialControl.hidden = heightUnit.value !== 'imperial';
        heightUnit.dataset.currentUnit = heightUnit.value;
        updateDemo();
    });

    weightUnit.addEventListener('change', function () {
        const previousUnit = weightUnit.dataset.currentUnit;
        const currentWeightKg = weightInKg(previousUnit);
        if (currentWeightKg !== null) {
            weightInput.value = weightUnit.value === 'lb'
                ? rounded(currentWeightKg / 0.45359237, 1)
                : rounded(currentWeightKg, 1);
        }

        if (weightUnit.value === 'lb') {
            weightInput.min = '44.1';
            weightInput.max = '661.4';
            weightLabel.textContent = 'lb';
        } else {
            weightInput.min = '20';
            weightInput.max = '300';
            weightLabel.textContent = 'kg';
        }
        weightUnit.dataset.currentUnit = weightUnit.value;
        updateDemo();
    });

    heightInput.addEventListener('input', updateDemo);
    heightFeetInput.addEventListener('input', updateDemo);
    heightInchesInput.addEventListener('input', updateDemo);
    weightInput.addEventListener('input', updateDemo);

    // Let the page scroll normally without changing a focused number field.
    document.querySelectorAll('.bmi-demo input[type="number"]').forEach(function (input) {
        input.addEventListener('wheel', function () {
            input.blur();
        }, { passive: true });
    });

    heightCmControl.hidden = heightUnit.value !== 'cm';
    heightImperialControl.hidden = heightUnit.value !== 'imperial';
    if (heightUnit.value !== heightUnit.dataset.currentUnit) {
        heightUnit.dispatchEvent(new Event('change'));
    }
    if (weightUnit.value !== weightUnit.dataset.currentUnit) {
        weightUnit.dispatchEvent(new Event('change'));
    }
    updateDemo();
}


// ---------- 3. BMI calculator unit conversion ----------
const bmiHeightUnit = document.getElementById('id_height_unit');

if (bmiHeightUnit) {
    const bmiHeightCm = document.getElementById('id_height_cm');
    const bmiHeightFeet = document.getElementById('id_height_feet');
    const bmiHeightInches = document.getElementById('id_height_inches');
    const bmiHeightCmControl = document.getElementById('bmi-height-cm-control');
    const bmiHeightImperialControl = document.getElementById('bmi-height-imperial-control');
    const bmiWeightUnit = document.getElementById('id_weight_unit');
    const bmiWeightValue = document.getElementById('id_weight_value');
    const bmiForm = document.querySelector('[data-bmi-form]');
    const bmiFormBound = bmiForm && bmiForm.dataset.bmiBound === 'true';

    function bmiNumberFrom(input) {
        if (input.value.trim() === '') {
            return null;
        }
        const value = Number(input.value);
        return Number.isFinite(value) ? value : null;
    }

    function bmiRounded(value, places) {
        const factor = 10 ** places;
        return Math.round(value * factor) / factor;
    }

    function bmiHeightInCm(unit) {
        if (unit === 'cm') {
            return bmiNumberFrom(bmiHeightCm);
        }
        const feet = bmiNumberFrom(bmiHeightFeet);
        const inches = bmiNumberFrom(bmiHeightInches);
        return feet === null || inches === null ? null : (feet * 12 + inches) * 2.54;
    }

    function showBmiHeightControl() {
        const metric = bmiHeightUnit.value === 'cm';
        bmiHeightCmControl.hidden = !metric;
        bmiHeightImperialControl.hidden = metric;
    }

    if (!bmiFormBound && root.dataset.unitsPreference === 'imperial') {
        bmiHeightUnit.value = 'imperial';
        bmiWeightUnit.value = 'lb';
    }
    bmiHeightUnit.dataset.currentUnit = bmiFormBound ? bmiHeightUnit.value : 'cm';
    bmiWeightUnit.dataset.currentUnit = bmiFormBound ? bmiWeightUnit.value : 'kg';
    showBmiHeightControl();
    bmiWeightValue.min = bmiWeightUnit.value === 'lb' ? '44.1' : '20';
    bmiWeightValue.max = bmiWeightUnit.value === 'lb' ? '661.4' : '300';

    bmiHeightUnit.addEventListener('change', function () {
        const currentHeightCm = bmiHeightInCm(bmiHeightUnit.dataset.currentUnit);

        if (bmiHeightUnit.value === 'imperial') {
            if (currentHeightCm !== null) {
                const totalInches = bmiRounded(currentHeightCm / 2.54, 1);
                let feet = Math.floor(totalInches / 12);
                let inches = bmiRounded(totalInches - feet * 12, 1);
                if (inches >= 12) {
                    feet += 1;
                    inches = 0;
                }
                bmiHeightFeet.value = feet;
                bmiHeightInches.value = inches;
            } else {
                bmiHeightFeet.value = '';
                bmiHeightInches.value = '';
            }
        } else {
            bmiHeightCm.value = currentHeightCm === null ? '' : bmiRounded(currentHeightCm, 1);
        }

        bmiHeightUnit.dataset.currentUnit = bmiHeightUnit.value;
        showBmiHeightControl();
    });

    bmiWeightUnit.addEventListener('change', function () {
        const previousUnit = bmiWeightUnit.dataset.currentUnit;
        const currentWeight = bmiNumberFrom(bmiWeightValue);
        if (currentWeight !== null) {
            const weightKg = previousUnit === 'lb' ? currentWeight * 0.45359237 : currentWeight;
            bmiWeightValue.value = bmiRounded(
                bmiWeightUnit.value === 'lb' ? weightKg / 0.45359237 : weightKg,
                1,
            );
        }

        bmiWeightUnit.dataset.currentUnit = bmiWeightUnit.value;
    });

    if (!bmiFormBound && bmiHeightUnit.value !== bmiHeightUnit.dataset.currentUnit) {
        bmiHeightUnit.dispatchEvent(new Event('change'));
    }
    if (!bmiFormBound && bmiWeightUnit.value !== bmiWeightUnit.dataset.currentUnit) {
        bmiWeightUnit.dispatchEvent(new Event('change'));
    }

    document.querySelectorAll('.bmi-measurement-field input[type="number"]').forEach(function (input) {
        input.addEventListener('wheel', function () {
            input.blur();
        }, { passive: true });
    });
}

// ---------- 4. Close buttons on messages ("BMI saved", "Profile updated"...) ----------
const closeButtons = document.querySelectorAll('.alert-close');
closeButtons.forEach(function (button) {
    button.addEventListener('click', function () {
        button.parentElement.remove();   // remove the whole message box
    });
});


// ---------- 5. "Are you sure?" before deleting ----------
// Any form with a data-confirm="..." attribute asks first. If the user clicks Cancel, nothing is sent.
const confirmForms = document.querySelectorAll('form[data-confirm]');
confirmForms.forEach(function (form) {
    form.addEventListener('submit', function (event) {
        const question = form.getAttribute('data-confirm');
        if (!confirm(question)) {
            event.preventDefault();   // stop the form from being submitted
        }
    });
});


// ---------- 6. Show or hide password fields ----------
const eyeIcon = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12Z"></path><circle cx="12" cy="12" r="3"></circle></svg>';
const eyeOffIcon = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 3l18 18M10.6 5.1A11.4 11.4 0 0 1 12 5c6.4 0 10 7 10 7a14.8 14.8 0 0 1-3.1 3.9M6.2 6.2C3.5 8.1 2 12 2 12s3.6 7 10 7c1.4 0 2.7-.4 3.8-.9"></path><path d="M9.9 9.9a3 3 0 0 0 4.2 4.2"></path></svg>';

document.querySelectorAll('input[type="password"]').forEach(function (input) {
    const wrapper = document.createElement('div');
    wrapper.className = 'password-field';
    input.parentNode.insertBefore(wrapper, input);
    wrapper.appendChild(input);

    const passwordName = /2|confirm/i.test(input.name) ? 'confirmation password' : 'password';
    const toggle = document.createElement('button');
    toggle.type = 'button';
    toggle.className = 'password-toggle';
    toggle.setAttribute('aria-label', 'Show ' + passwordName);
    toggle.setAttribute('aria-pressed', 'false');
    toggle.innerHTML = eyeIcon;
    toggle.addEventListener('click', function () {
        const showPassword = input.type === 'password';
        input.type = showPassword ? 'text' : 'password';
        toggle.setAttribute('aria-label', (showPassword ? 'Hide ' : 'Show ') + passwordName);
        toggle.setAttribute('aria-pressed', String(showPassword));
        toggle.innerHTML = showPassword ? eyeOffIcon : eyeIcon;
        input.focus();
    });
    wrapper.appendChild(toggle);
});

// ---------- 7. Weekly workout and meal screens ----------
(function initializeWeeklyScreens() {
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const recoveryQuotes = [
        'Rest is part of progress.',
        'Your body deserves time to recover.',
        'Consistency is built through balance, not exhaustion.',
        'Slow down. Strength is built while you rest.',
    ];

    function loadJson(url) {
        return fetch(url, { credentials: 'same-origin' }).then(function (response) {
            if (!response.ok) {
                throw new Error('Could not load ' + url + ' (' + response.status + ').');
            }
            return response.json();
        });
    }

    function setPanelVisible(panel, visible) {
        panel.classList.toggle('is-hidden', !visible);
        panel.setAttribute('aria-hidden', String(!visible));
        if (visible) {
            panel.classList.remove('is-entering');
            void panel.offsetWidth;
            panel.classList.add('is-entering');
        } else {
            panel.classList.remove('is-entering');
        }
    }

    function switchDay(screen, dayKey, updateHistory) {
        const panel = screen.querySelector('[data-day-panel="' + dayKey + '"]');
        const link = screen.querySelector('[data-day-link="' + dayKey + '"]');
        if (!panel || !link) {
            return false;
        }

        screen.querySelectorAll('[data-day-panel]').forEach(function (item) {
            setPanelVisible(item, item === panel);
        });
        screen.querySelectorAll('[data-day-link]').forEach(function (item) {
            const selected = item === link;
            item.classList.toggle('is-selected', selected);
            if (selected) {
                item.setAttribute('aria-current', 'date');
            } else {
                item.removeAttribute('aria-current');
            }
        });
        if (updateHistory) {
            const url = new URL(window.location.href);
            url.searchParams.set('day', dayKey);
            window.history.pushState({ day: dayKey }, '', url);
        }

        if (panel.querySelector('.recovery-quote')) {
            const quote = panel.querySelector('.recovery-quote');
            quote.textContent = recoveryQuotes[Math.floor(Math.random() * recoveryQuotes.length)];
        }
        panel.dispatchEvent(new CustomEvent('fittrack:day-shown'));
        return true;
    }

    document.querySelectorAll('[data-week-switcher]').forEach(function (screen) {
        screen.querySelectorAll('[data-day-link]').forEach(function (link) {
            link.addEventListener('click', function (event) {
                if (switchDay(screen, link.dataset.dayLink, true)) {
                    event.preventDefault();
                }
            });
        });
    });

    window.addEventListener('popstate', function () {
        const dayKey = new URL(window.location.href).searchParams.get('day');
        if (!dayKey) {
            return;
        }
        document.querySelectorAll('[data-week-switcher]').forEach(function (screen) {
            switchDay(screen, dayKey, false);
        });
    });

    function cleanExerciseName(name) {
        return (name || '')
            .replace(/\s+\d+\s*x\s*[\d-]+(?:s|sec)?(?:\/[\w]+)?$/i, '')
            .replace(/\s+/g, ' ')
            .trim()
            .toLowerCase();
    }

    function initWorkoutScreen(screen) {
        const url = screen.dataset.exerciseMediaUrl;
        if (!url) {
            return;
        }
        loadJson(url).then(function (data) {
            const exercises = data.exercises || {};
            const reduced = reducedMotion;
            const timers = new WeakMap();
            let thumbnailObserver = null;
            let activeDialogTimer = null;

            function findMedia(name) {
                return exercises[cleanExerciseName(name)] || null;
            }

            function setMuscleChip(row, entry) {
                let muscleChip = row.querySelector('[data-muscle-chip]');
                const muscle = entry && entry.muscle;
                if (!muscle) {
                    if (muscleChip) {
                        muscleChip.remove();
                    }
                    return;
                }
                if (!muscleChip) {
                    muscleChip = document.createElement('span');
                    muscleChip.dataset.muscleChip = '';
                    row.querySelector('.exercise-chips').appendChild(muscleChip);
                }
                muscleChip.textContent = muscle;
            }

            function stopTimer(target, timerStore) {
                const timer = timerStore.get(target);
                if (timer) {
                    window.clearInterval(timer);
                    timerStore.delete(target);
                }
            }

            function animateFrames(image, frames, timerStore) {
                stopTimer(image, timerStore);
                if (!frames || frames.length < 2 || reduced) {
                    return;
                }
                let frame = 0;
                const timer = window.setInterval(function () {
                    frame = (frame + 1) % frames.length;
                    image.src = frames[frame];
                }, 700);
                timerStore.set(image, timer);
            }

            function addThumbnail(row) {
                const entry = findMedia(row.dataset.exerciseName);
                const thumb = row.querySelector('[data-exercise-thumb]');
                if (!entry || !thumb || (!entry.frames && !entry.image)) {
                    return;
                }
                const image = document.createElement('img');
                image.className = 'exercise-thumb-image';
                image.alt = '';
                image.loading = 'lazy';
                image.addEventListener('error', function () {
                    stopTimer(image, timers);
                    image.remove();
                }, { once: true });
                thumb.appendChild(image);
                const source = entry.frames ? entry.frames[0] : entry.image;
                if (!thumbnailObserver) {
                    image.src = source;
                    animateFrames(image, entry.frames, timers);
                    return;
                }
                image.dataset.mediaSource = source;
                thumb.dataset.mediaFrames = JSON.stringify(entry.frames || []);
                thumbnailObserver.observe(thumb);
            }

            if ('IntersectionObserver' in window) {
                thumbnailObserver = new IntersectionObserver(function (entries) {
                    entries.forEach(function (item) {
                        const image = item.target.querySelector('img.exercise-thumb-image');
                        if (!image) {
                            return;
                        }
                        if (item.isIntersecting) {
                            if (!image.src) {
                                image.src = image.dataset.mediaSource;
                            }
                            animateFrames(image, JSON.parse(item.target.dataset.mediaFrames || '[]'), timers);
                        } else {
                            stopTimer(image, timers);
                        }
                    });
                }, { rootMargin: '40px' });
            }

            function setViewerMedia(viewer, entry, name) {
                const mediaBox = viewer.querySelector('.exercise-viewer-media');
                const image = viewer.querySelector('[data-exercise-image]');
                const video = viewer.querySelector('[data-exercise-video]');
                const placeholder = viewer.querySelector('[data-exercise-placeholder]');
                stopTimer(image, timers);
                video.pause();
                video.removeAttribute('src');
                video.load();
                video.onerror = null;
                video.hidden = true;
                image.hidden = true;
                image.removeAttribute('src');
                image.onerror = null;
                image.dataset.fallbackUsed = 'false';
                placeholder.hidden = false;
                mediaBox.classList.remove('is-changing');
                void mediaBox.offsetWidth;
                mediaBox.classList.add('is-changing');

                viewer.querySelector('[data-exercise-instruction]').textContent =
                    entry && entry.instruction
                        ? entry.instruction
                        : 'Follow the written plan and keep each movement controlled. Stop if anything feels painful.';
                viewer.querySelector('[data-exercise-muscle]').textContent =
                    entry && entry.muscle ? entry.muscle : 'Not specified in plan';
                viewer.querySelector('[data-exercise-safety]').textContent =
                    entry && entry.safety ? entry.safety : 'Choose a comfortable range of motion.';
                if (!entry) {
                    return;
                }

                image.onerror = function () {
                    if (entry.image && image.dataset.fallbackUsed !== 'true') {
                        image.dataset.fallbackUsed = 'true';
                        image.src = entry.image;
                    } else {
                        stopTimer(image, timers);
                        image.hidden = true;
                        image.removeAttribute('src');
                        placeholder.hidden = false;
                    }
                };
                video.onerror = function () {
                    video.pause();
                    video.hidden = true;
                    video.removeAttribute('src');
                    if (entry.frames && entry.frames.length) {
                        image.src = entry.frames[0];
                        image.hidden = false;
                        placeholder.hidden = true;
                        animateFrames(image, entry.frames, timers);
                    } else if (entry.image) {
                        image.src = entry.image;
                        image.hidden = false;
                        placeholder.hidden = true;
                    } else {
                        placeholder.hidden = false;
                    }
                };
                if (entry.video) {
                    video.src = entry.video;
                    video.hidden = false;
                    placeholder.hidden = true;
                    video.play().catch(function (error) {
                        console.info('Exercise video could not autoplay:', error);
                    });
                } else if (entry.frames && entry.frames.length) {
                    image.alt = entry.alt || name + ' demonstration';
                    image.dataset.fallbackUsed = 'false';
                    image.src = entry.frames[0];
                    image.hidden = false;
                    placeholder.hidden = true;
                    animateFrames(image, entry.frames, timers);
                } else if (entry.image) {
                    image.alt = entry.alt || name + ' demonstration';
                    image.dataset.fallbackUsed = 'true';
                    image.src = entry.image;
                    image.hidden = false;
                    placeholder.hidden = true;
                }
            }

            screen.querySelectorAll('[data-day-panel]').forEach(function (panel) {
                const viewer = panel.querySelector('[data-exercise-viewer]');
                panel.querySelectorAll('[data-exercise-row]').forEach(function (row) {
                    setMuscleChip(row, findMedia(row.dataset.exerciseName));
                    addThumbnail(row);
                });
                if (!viewer) {
                    return;
                }

                function focusExercise(row) {
                    const name = row.dataset.exerciseName;
                    const displayName = row.querySelector('.exercise-copy > strong').textContent;
                    const entry = findMedia(name);
                    viewer.dataset.exerciseName = name;
                    viewer.querySelector('[data-exercise-title]').textContent = displayName;
                    setViewerMedia(viewer, entry, displayName);
                    setMuscleChip(row, entry);
                    panel.querySelectorAll('[data-exercise-row]').forEach(function (item) {
                        item.classList.toggle('is-focused', item === row);
                    });
                }

                panel.querySelectorAll('[data-exercise-row]').forEach(function (row) {
                    const focusButton = row.querySelector('[data-focus-exercise]');
                    if (focusButton) {
                        focusButton.addEventListener('focus', function () { focusExercise(row); });
                        focusButton.addEventListener('click', function () { focusExercise(row); });
                    }
                    row.addEventListener('pointerenter', function () { focusExercise(row); });
                    const openButton = row.querySelector('[data-open-exercise]');
                    if (openButton) {
                        openButton.addEventListener('click', function () {
                            focusExercise(row);
                            openExerciseDialog(
                                row.querySelector('.exercise-copy > strong').textContent,
                                findMedia(row.dataset.exerciseName),
                            );
                        });
                    }
                });
                function focusFirstExercise() {
                    if (panel.classList.contains('is-hidden')) {
                        return;
                    }
                    const firstRow = panel.querySelector('[data-exercise-row]');
                    if (firstRow) {
                        focusExercise(firstRow);
                    }
                }
                panel.addEventListener('fittrack:day-shown', focusFirstExercise);
                focusFirstExercise();
            });

            function openExerciseDialog(title, entry) {
                let dialog = document.querySelector('.exercise-preview-dialog');
                if (!dialog) {
                    dialog = document.createElement('dialog');
                    dialog.className = 'exercise-preview-dialog';
                    const header = document.createElement('header');
                    const heading = document.createElement('h2');
                    const close = document.createElement('button');
                    const media = document.createElement('div');
                    close.type = 'button';
                    close.className = 'btn btn-outline btn-sm';
                    close.textContent = 'Close';
                    close.addEventListener('click', function () { dialog.close(); });
                    media.className = 'exercise-viewer-media';
                    header.append(heading, close);
                    dialog.append(header, media);
                    document.body.appendChild(dialog);
                    dialog.addEventListener('click', function (event) {
                        if (event.target === dialog) {
                            dialog.close();
                        }
                    });
                }

                const heading = dialog.querySelector('h2');
                const media = dialog.querySelector('.exercise-viewer-media');
                heading.textContent = title;
                media.replaceChildren();
                if (activeDialogTimer) {
                    window.clearInterval(activeDialogTimer);
                    activeDialogTimer = null;
                }
                if (entry && entry.video) {
                    const video = document.createElement('video');
                    video.src = entry.video;
                    video.controls = true;
                    video.playsInline = true;
                    video.muted = true;
                    video.loop = true;
                    video.preload = 'none';
                    media.appendChild(video);
                    video.play().catch(function (error) {
                        console.info('Exercise video could not autoplay:', error);
                    });
                } else if (entry && entry.frames && entry.frames.length) {
                    const image = document.createElement('img');
                    image.src = entry.frames[0];
                    image.alt = entry.alt || title + ' demonstration';
                    media.appendChild(image);
                    if (!reducedMotion && entry.frames.length > 1) {
                        let frame = 0;
                        activeDialogTimer = window.setInterval(function () {
                            frame = (frame + 1) % entry.frames.length;
                            image.src = entry.frames[frame];
                        }, 700);
                    }
                } else if (entry && entry.image) {
                    const image = document.createElement('img');
                    image.src = entry.image;
                    image.alt = entry.alt || title + ' demonstration';
                    media.appendChild(image);
                } else {
                    const placeholder = document.createElement('p');
                    placeholder.className = 'exercise-media-placeholder';
                    placeholder.textContent = 'No licensed local demo is available for this movement.';
                    media.appendChild(placeholder);
                }
                dialog.addEventListener('close', function () {
                    if (activeDialogTimer) {
                        window.clearInterval(activeDialogTimer);
                        activeDialogTimer = null;
                    }
                }, { once: true });
                dialog.showModal();
            }
        }).catch(function (error) {
            console.error('Exercise media mapping could not be loaded:', error);
        });
    }

    document.querySelectorAll('.workout-screen').forEach(function (screen) {
        initWorkoutCompletion(screen);
        initWorkoutCardScreen(screen);
    });

    function exerciseSlug(value) {
        let name = (value || '').trim().replace(/^\s*active recovery\s*[-:]\s*/i, '');
        const detail = name.match(/\(([^()]*)\)/);
        if (detail) {
            if (/\b\d+\s*[x×]\s*\d+/i.test(detail[1])) {
                name = detail[1];
            } else {
                name = name.replace(detail[0], ' ');
            }
        }
        name = name
            .replace(/\b\d+\s*[x×]\s*\d+(?:\s*[-–/]\s*\d+)?(?:\s*(?:s|sec|secs|reps?|m|metres?|meters?))?(?:\s*\/\s*(?:leg|side))?\b/gi, ' ')
            .replace(/\b\d+(?:\.\d+)?\s*(?:minutes?|mins?|seconds?|secs?|sec|s|metres?|meters?|m)\b/gi, ' ')
            .replace(/\b(?:split into two|continuous or split into two)\b.*$/i, ' ')
            .replace(/^\s*(?:or|and)\s+/i, '')
            .toLowerCase();
        return name.replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '');
    }

    function exerciseDisplay(rawName) {
        let title = rawName || '';
        const sets = title.match(/\b\d+\s*[x×]\s*\d+(?:\s*[-–]\s*\d+)?(?:s|sec|secs|reps?)?(?:\s*\/\s*(?:leg|side))?\b/i);
        const duration = title.match(/\b\d+(?:\.\d+)?\s*(?:minutes?|mins?|seconds?|secs?|sec|s)\b/i);
        const detail = title.match(/\(([^()]*)\)/);
        if (detail) {
            if (/\b\d+\s*[x×]\s*\d+/i.test(detail[1])) {
                title = detail[1];
            } else {
                title = title.replace(detail[0], ' ');
            }
        }
        title = title
            .replace(/\b\d+\s*[x×]\s*\d+(?:\s*[-–]\s*\d+)?(?:s|sec|secs|reps?)?(?:\s*\/\s*(?:leg|side))?\b/i, ' ')
            .replace(/\b\d+(?:\.\d+)?\s*(?:minutes?|mins?|seconds?|secs?|sec|s)\b/i, ' ')
            .replace(/\s+/g, ' ')
            .replace(/\s*[-:]\s*$/, '')
            .trim();
        return {
            title: title || rawName,
            prescription: sets ? sets[0].replace(/\s+/g, '') : duration ? duration[0] : '',
        };
    }

    function initWorkoutCompletion(screen) {
        const toast = screen.querySelector('[data-workout-toast]');
        let toastTimer = null;
        let saving = false;

        function setCardState(form, completed) {
            const card = form.closest('[data-exercise-card]');
            const button = form.querySelector('.exercise-check-button');
            const completionInput = form.querySelector('[name="completed"]');
            const badge = card.querySelector('.exercise-done-badge');
            const visual = button.querySelector('.exercise-checkbox-visual');
            const label = button.querySelector('[data-completion-label]');
            const title = card.querySelector('[data-exercise-title]').textContent.trim();

            card.classList.toggle('is-complete', completed);
            badge.hidden = !completed;
            visual.textContent = completed ? '✓' : '';
            label.textContent = completed ? 'Done' : 'Mark done';
            button.setAttribute('aria-pressed', String(completed));
            button.setAttribute('aria-label', completed ? 'Mark ' + title + ' incomplete' : 'Mark ' + title + ' done');
            completionInput.value = completed ? '0' : '1';
        }

        function setDayProgress(panel, dayDone, dayTotal) {
            const percent = dayTotal ? Math.round(dayDone / dayTotal * 100) : 0;
            panel.dataset.dayDone = String(dayDone);
            panel.dataset.dayTotal = String(dayTotal);
            panel.querySelector('[data-day-completion-label]').textContent =
                dayDone + ' of ' + dayTotal + ' complete';
            panel.querySelector('[data-day-completion-percent]').textContent = percent + '%';
            const progress = panel.querySelector('[data-day-progress]');
            progress.setAttribute('aria-valuenow', String(percent));
            progress.querySelector('span').style.width = percent + '%';
        }

        function setWeeklyProgress(weekDone, weekTotal) {
            const percent = weekTotal ? Math.round(weekDone / weekTotal * 100) : 0;
            screen.dataset.weekDone = String(weekDone);
            screen.dataset.weekTotal = String(weekTotal);
            const ring = screen.querySelector('[data-weekly-ring]');
            ring.setAttribute('aria-label', 'Weekly workout completion: ' + percent + ' percent');
            ring.querySelector('strong').textContent = percent + '%';
            ring.querySelector('.ring-value').style.strokeDashoffset = String(100 - percent);
        }

        function setDayChip(dateKey, dayDone, dayTotal) {
            const link = screen.querySelector('[data-day-link="' + dateKey + '"]');
            if (!link || link.classList.contains('is-recovery')) {
                return;
            }
            const isDone = dayTotal > 0 && dayDone === dayTotal;
            link.classList.toggle('is-done', isDone);
            link.querySelector('small').textContent = isDone ? 'Done' : 'Workout';
            const state = link.querySelector('.week-day-state');
            if (isDone) {
                state.textContent = '✓';
            } else {
                const dot = document.createElement('i');
                state.replaceChildren(dot);
            }
        }

        function showSaveError() {
            toast.textContent = 'Could not save your update. Please try again.';
            toast.hidden = false;
            window.clearTimeout(toastTimer);
            toastTimer = window.setTimeout(function () {
                toast.hidden = true;
            }, 4000);
        }

        screen.querySelectorAll('.exercise-completion-form').forEach(function (form) {
            form.addEventListener('submit', async function (event) {
                if (typeof window.fetch !== 'function' || typeof window.FormData !== 'function') {
                    return;
                }
                event.preventDefault();
                if (saving) {
                    return;
                }

                const panel = form.closest('[data-day-panel]');
                const button = form.querySelector('.exercise-check-button');
                const completionInput = form.querySelector('[name="completed"]');
                const wantsCompleted = completionInput.value === '1';
                const wasCompleted = button.getAttribute('aria-pressed') === 'true';
                const dayDone = Number(panel.dataset.dayDone);
                const dayTotal = Number(panel.dataset.dayTotal);
                const weekDone = Number(screen.dataset.weekDone);
                const weekTotal = Number(screen.dataset.weekTotal);
                const delta = wantsCompleted === wasCompleted ? 0 : wantsCompleted ? 1 : -1;
                const buttons = Array.from(screen.querySelectorAll('.exercise-check-button:not(.is-disabled)'));
                const disabledState = buttons.map(function (item) { return item.disabled; });
                const formData = new window.FormData(form);
                const csrfToken = form.querySelector('[name="csrfmiddlewaretoken"]').value;

                saving = true;
                buttons.forEach(function (item) { item.disabled = true; });
                button.setAttribute('aria-busy', 'true');
                setCardState(form, wantsCompleted);
                setDayProgress(panel, Math.max(0, Math.min(dayTotal, dayDone + delta)), dayTotal);
                setWeeklyProgress(Math.max(0, Math.min(weekTotal, weekDone + delta)), weekTotal);
                setDayChip(panel.dataset.dayPanel, Number(panel.dataset.dayDone), dayTotal);

                try {
                    const response = await window.fetch(form.action, {
                        method: 'POST',
                        credentials: 'same-origin',
                        headers: {
                            'X-Requested-With': 'XMLHttpRequest',
                            'Accept': 'application/json',
                            'X-CSRFToken': csrfToken,
                        },
                        body: formData,
                    });
                    if (!response.ok) {
                        throw new Error('Exercise update failed with status ' + response.status + '.');
                    }
                    const result = await response.json();
                    if (
                        result.ok !== true
                        || typeof result.completed !== 'boolean'
                        || !Number.isInteger(result.day_done)
                        || !Number.isInteger(result.day_total)
                        || !Number.isInteger(result.week_done)
                        || !Number.isInteger(result.week_total)
                    ) {
                        throw new Error('Exercise update response was incomplete.');
                    }
                    setCardState(form, result.completed);
                    setDayProgress(panel, result.day_done, result.day_total);
                    setWeeklyProgress(result.week_done, result.week_total);
                    setDayChip(panel.dataset.dayPanel, result.day_done, result.day_total);
                    toast.hidden = true;
                } catch (error) {
                    console.error('Exercise completion could not be saved:', error);
                    setCardState(form, wasCompleted);
                    setDayProgress(panel, dayDone, dayTotal);
                    setWeeklyProgress(weekDone, weekTotal);
                    setDayChip(panel.dataset.dayPanel, dayDone, dayTotal);
                    showSaveError();
                } finally {
                    saving = false;
                    button.removeAttribute('aria-busy');
                    buttons.forEach(function (item, index) {
                        item.disabled = disabledState[index];
                    });
                }
            });
        });
    }

    function initWorkoutCardScreen(screen) {
        screen.querySelectorAll('.workout-day-panel.is-workout-day').forEach(function (panel) {
            const value = panel.querySelector('[data-duration-value]');
            const label = panel.querySelector('[data-duration-label]');
            if (!value || !label) {
                return;
            }
            if (/^\s*active recovery\s*[-:]/i.test(panel.dataset.workoutDetails || '')) {
                const metric = panel.querySelector('[data-duration-metric]');
                if (metric) {
                    metric.hidden = true;
                }
                return;
            }

            const exerciseNames = Array.from(
                panel.querySelectorAll('[data-exercise-card]'),
                function (card) { return card.dataset.planText || card.dataset.exerciseName || ''; },
            );
            let explicitSeconds = 0;
            let hasExplicitTime = false;
            exerciseNames.forEach(function (name) {
                const timedSets = /\b(\d+)\s*[x×]\s*(\d+(?:\.\d+)?)\s*(hours?|hrs?|minutes?|mins?|seconds?|secs?|sec|s)\b/gi;
                const withoutTimedSets = name.replace(timedSets, function (_match, sets, amount, unit) {
                    const normalizedUnit = unit.toLowerCase();
                    const multiplier = /^(?:h|hr|hour)/.test(normalizedUnit)
                        ? 3600
                        : /^(?:m|min|minute)/.test(normalizedUnit) ? 60 : 1;
                    explicitSeconds += Number(sets) * Number(amount) * multiplier;
                    hasExplicitTime = true;
                    return ' ';
                });
                const duration = /(\d+(?:\.\d+)?)\s*(hours?|hrs?|minutes?|mins?|seconds?|secs?|sec|s)\b/gi;
                let match;
                while ((match = duration.exec(withoutTimedSets)) !== null) {
                    const normalizedUnit = match[2].toLowerCase();
                    const multiplier = /^(?:h|hr|hour)/.test(normalizedUnit)
                        ? 3600
                        : /^(?:m|min|minute)/.test(normalizedUnit) ? 60 : 1;
                    explicitSeconds += Number(match[1]) * multiplier;
                    hasExplicitTime = true;
                }
            });

            if (hasExplicitTime) {
                value.textContent = Math.max(1, Math.ceil(explicitSeconds / 60)) + ' min';
                label.textContent = 'Duration';
                return;
            }

            let setCount = 0;
            exerciseNames.forEach(function (name) {
                const sets = /\b(\d+)\s*[x×]\s*\d+/g;
                let match;
                let exerciseSets = 0;
                while ((match = sets.exec(name)) !== null) {
                    exerciseSets += Number(match[1]);
                }
                setCount += exerciseSets || 3;
            });
            value.textContent = '~' + (setCount * 3 + 5) + ' min';
            label.textContent = 'Estimated';
        });

        const url = screen.dataset.exerciseMediaUrl;
        if (!url) {
            return;
        }
        const videoUrlsPromise = screen.dataset.exerciseVideosUrl
            ? loadJson(screen.dataset.exerciseVideosUrl).catch(function (error) {
                console.error('Exercise video links could not be loaded:', error);
                return {};
            })
            : Promise.resolve({});
        Promise.all([loadJson(url), videoUrlsPromise]).then(function (results) {
            const data = results[0];
            const videoUrls = results[1] || {};
            const exercises = data.exercises || {};
            const dialog = screen.querySelector('[data-exercise-dialog]');
            const dialogDemo = dialog.querySelector('[data-dialog-demo]');
            let activeDialogMedia = null;
            let activeDialogFrameTimer = null;
            let demoObserver = null;
            const frameTimers = new WeakMap();
            const checkedAnimations = new WeakSet();

            function findMedia(name) {
                return exercises[exerciseSlug(name)] || null;
            }

            function watchVideoUrl(name, entry) {
                const url = videoUrls[exerciseSlug(name)] || (entry && entry.video_url);
                if (url) {
                    return url;
                }
                return 'https://www.youtube.com/results?search_query='
                    + encodeURIComponent(exerciseDisplay(name).title + ' proper form tutorial');
            }

            function primaryMuscles(entry) {
                return (entry.primary_muscles || [])
                    .filter(Boolean)
                    .map(function (muscle) {
                        return muscle.replace(/\b[a-z]/g, function (letter) { return letter.toUpperCase(); });
                    })
                    .join(', ');
            }

            function appendChips(card, entry) {
                const chips = card.querySelector('[data-exercise-chips]');
                const prescription = exerciseDisplay(card.dataset.exerciseName);
                const title = card.querySelector('[data-exercise-title]');
                title.textContent = prescription.title;
                const prescriptionChip = chips.querySelector('[data-prescription]');
                if (prescription.prescription) {
                    prescriptionChip.textContent = prescription.prescription;
                    prescriptionChip.hidden = false;
                }
                const muscles = entry ? primaryMuscles(entry) : '';
                if (muscles) {
                    const muscleChip = document.createElement('span');
                    muscleChip.className = 'exercise-chip exercise-muscle-chip';
                    muscleChip.dataset.muscleChip = '';
                    muscleChip.textContent = muscles;
                    chips.appendChild(muscleChip);
                }
            }

            function makeImage(demo, entry, name, animate) {
                const canAnimate = animate && !reducedMotion;
                const animatedSource = entry.anim || entry.gif || '';
                demo.querySelectorAll('img, video').forEach(function (media) { media.remove(); });
                const image = document.createElement('img');
                image.className = 'exercise-demo-image';
                image.alt = entry.alt || name + ' demonstration';
                image.loading = 'lazy';
                image.dataset.currentSource = entry.poster ? 'poster' : entry.anim ? 'anim' : 'gif';
                image.src = entry.poster || animatedSource;
                image.addEventListener('load', function () {
                    const placeholder = demo.querySelector('[data-demo-placeholder]');
                    if (placeholder) {
                        placeholder.hidden = true;
                    }
                });
                image.addEventListener('error', function () {
                    if (image.dataset.currentSource === 'poster' && canAnimate && animatedSource) {
                        image.dataset.currentSource = entry.anim ? 'anim' : 'gif';
                        image.src = animatedSource;
                    } else if (image.dataset.currentSource === 'anim' && canAnimate && entry.gif) {
                        image.dataset.currentSource = 'gif';
                        image.src = entry.gif;
                    } else {
                        image.remove();
                        const placeholder = demo.querySelector('[data-demo-placeholder]');
                        if (placeholder) {
                            placeholder.hidden = false;
                        }
                    }
                });
                demo.appendChild(image);
                if (canAnimate) {
                    image.dataset.animSource = entry.anim || '';
                    image.dataset.gifSource = entry.gif || '';
                }
                return image;
            }

            function makeFrameDemo(demo, entry, name) {
                const frames = Array.isArray(entry.frames) ? entry.frames.slice(0, 2) : [];
                if (frames.length < 2) {
                    return false;
                }
                demo.querySelectorAll('img, video').forEach(function (media) { media.remove(); });
                frames.forEach(function (source, index) {
                    const image = document.createElement('img');
                    image.className = 'exercise-demo-frame' + (index === 0 ? ' is-active' : '');
                    image.src = source;
                    image.alt = index === 0 ? (entry.alt || name + ' demonstration') : '';
                    image.setAttribute('aria-hidden', index === 0 ? 'false' : 'true');
                    image.loading = 'lazy';
                    image.dataset.demoFrame = String(index);
                    image.addEventListener('load', function () {
                        if (index === 0) {
                            const placeholder = demo.querySelector('[data-demo-placeholder]');
                            if (placeholder) {
                                placeholder.hidden = true;
                            }
                        }
                    });
                    image.addEventListener('error', function () {
                        image.remove();
                        if (index === 0) {
                            const fallbackFrame = demo.querySelector('[data-demo-frame="1"]');
                            if (fallbackFrame) {
                                fallbackFrame.classList.add('is-active');
                                fallbackFrame.setAttribute('aria-hidden', 'false');
                            } else {
                                const placeholder = demo.querySelector('[data-demo-placeholder]');
                                if (placeholder) {
                                    placeholder.hidden = false;
                                }
                            }
                        } else if (!demo.querySelector('[data-demo-frame="0"]')) {
                            const placeholder = demo.querySelector('[data-demo-placeholder]');
                            if (placeholder) {
                                placeholder.hidden = false;
                            }
                        }
                    });
                    demo.appendChild(image);
                });
                return true;
            }

            function verifyImageAnimation(image, entry, name) {
                if (checkedAnimations.has(image) || !Array.isArray(entry.frames) || entry.frames.length < 2) {
                    return;
                }
                window.setTimeout(function () {
                    if (!image.isConnected || !['anim', 'gif'].includes(image.dataset.currentSource) || !image.complete) {
                        return;
                    }
                    const canvas = document.createElement('canvas');
                    canvas.width = 24;
                    canvas.height = 15;
                    const context = canvas.getContext('2d', { willReadFrequently: true });
                    if (!context) {
                        return;
                    }
                    let firstFrame;
                    try {
                        context.drawImage(image, 0, 0, canvas.width, canvas.height);
                        firstFrame = context.getImageData(0, 0, canvas.width, canvas.height).data;
                    } catch (error) {
                        return;
                    }
                    window.setTimeout(function () {
                        if (!image.isConnected || !['anim', 'gif'].includes(image.dataset.currentSource) || !image.complete) {
                            return;
                        }
                        try {
                            context.drawImage(image, 0, 0, canvas.width, canvas.height);
                            const nextFrame = context.getImageData(0, 0, canvas.width, canvas.height).data;
                            const changed = firstFrame.some(function (value, index) {
                                return value !== nextFrame[index];
                            });
                            checkedAnimations.add(image);
                            if (!changed) {
                                const card = image.closest('[data-exercise-card]');
                                if (card && makeFrameDemo(card.querySelector('[data-exercise-demo]'), entry, name)) {
                                    startDemo(card);
                                }
                            }
                        } catch (error) {
                            return;
                        }
                    }, 850);
                }, 100);
            }

            function startDemo(card) {
                const entry = findMedia(card.dataset.exerciseName);
                if (!entry) {
                    return;
                }
                const demo = card.querySelector('[data-exercise-demo]');
                const video = demo.querySelector('video');
                if (video) {
                    if (!reducedMotion && !video.src && video.dataset.videoSource) {
                        video.src = video.dataset.videoSource;
                        video.load();
                        video.play().catch(function () {});
                    }
                    return;
                }
                const frames = Array.from(demo.querySelectorAll('[data-demo-frame]'));
                if (frames.length > 1) {
                    if (!reducedMotion && !frameTimers.has(card)) {
                        let activeFrame = 0;
                        const timer = window.setInterval(function () {
                            activeFrame = 1 - activeFrame;
                            frames.forEach(function (frame, index) {
                                frame.classList.toggle('is-active', index === activeFrame);
                                frame.setAttribute('aria-hidden', index === activeFrame ? 'false' : 'true');
                            });
                        }, 800);
                        frameTimers.set(card, timer);
                    }
                    return;
                }
                const image = demo.querySelector('img');
                const animationSource = image && (image.dataset.animSource || image.dataset.gifSource);
                if (image && !reducedMotion && animationSource && image.dataset.currentSource !== 'anim' && image.dataset.currentSource !== 'gif') {
                    image.dataset.currentSource = image.dataset.animSource ? 'anim' : 'gif';
                    image.addEventListener('load', function () {
                        verifyImageAnimation(image, entry, card.dataset.exerciseName);
                    }, { once: true });
                    image.src = animationSource;
                }
            }

            function stopDemo(card) {
                const demo = card.querySelector('[data-exercise-demo]');
                const frameTimer = frameTimers.get(card);
                if (frameTimer) {
                    window.clearInterval(frameTimer);
                    frameTimers.delete(card);
                }
                const frames = demo.querySelectorAll('[data-demo-frame]');
                frames.forEach(function (frame, index) {
                    frame.classList.toggle('is-active', index === 0);
                    frame.setAttribute('aria-hidden', index === 0 ? 'false' : 'true');
                });
                const video = demo.querySelector('video');
                if (video) {
                    video.pause();
                    video.removeAttribute('src');
                    video.load();
                }
                const image = demo.querySelector('img');
                const poster = entryPoster(card);
                if (image && !reducedMotion && image.dataset.currentSource !== 'poster' && poster) {
                    image.dataset.currentSource = 'poster';
                    image.src = poster;
                }
            }

            function entryPoster(card) {
                const entry = findMedia(card.dataset.exerciseName);
                return entry ? entry.poster : '';
            }

            function setupDemo(card, entry) {
                const demo = card.querySelector('[data-exercise-demo]');
                const placeholder = demo.querySelector('[data-demo-placeholder]');
                const label = placeholder.querySelector('[data-placeholder-label]');
                const name = card.dataset.exerciseName;
                let title = card.querySelector('[data-exercise-title]').textContent.trim();
                const panel = card.closest('.workout-day-panel');
                const isRecoveryActivity = /^\s*active recovery\s*[-:]/i.test(panel.dataset.workoutDetails || '');
                appendChips(card, entry);
                title = card.querySelector('[data-exercise-title]').textContent.trim();
                if (isRecoveryActivity) {
                    title = title.replace(/^\s*active recovery\s*[-:]\s*/i, '').trim();
                    card.querySelector('[data-exercise-title]').textContent = title;
                    label.textContent = title;
                    placeholder.classList.add('is-recovery-activity');
                    const icon = placeholder.querySelector('.nav-icon use');
                    if (icon) {
                        icon.setAttribute('href', '#icon-leaf');
                    }
                } else {
                    label.textContent = title;
                    placeholder.classList.remove('is-cardio-placeholder');
                }
                if (!entry) {
                    return;
                }
                placeholder.hidden = false;
                if (entry.video) {
                    const video = document.createElement('video');
                    video.className = 'exercise-demo-video';
                    video.muted = true;
                    video.loop = true;
                    video.autoplay = true;
                    video.playsInline = true;
                    video.preload = 'none';
                    video.poster = entry.poster;
                    video.dataset.videoSource = entry.video;
                    video.addEventListener('loadeddata', function () { placeholder.hidden = true; });
                    video.addEventListener('error', function () {
                        if (!makeFrameDemo(demo, entry, name)) {
                            makeImage(demo, entry, name, false);
                        }
                        if (demoObserver) {
                            demoObserver.observe(card);
                        }
                    }, { once: true });
                    demo.appendChild(video);
                    placeholder.hidden = true;
                } else if (!makeFrameDemo(demo, entry, name)) {
                    if (entry.anim || entry.gif) {
                        makeImage(demo, entry, name, true);
                        return;
                    }
                    placeholder.hidden = false;
                }
            }

            function showDialog(card) {
                const name = card.dataset.exerciseName;
                const entry = findMedia(name);
                const title = card.querySelector('[data-exercise-title]').textContent;
                dialog.querySelector('[data-dialog-title]').textContent = title;
                const demo = dialogDemo;
                demo.replaceChildren();
                if (activeDialogFrameTimer) {
                    window.clearInterval(activeDialogFrameTimer);
                    activeDialogFrameTimer = null;
                }
                if (activeDialogMedia) {
                    activeDialogMedia.pause();
                    activeDialogMedia.removeAttribute('src');
                    activeDialogMedia.load();
                    activeDialogMedia = null;
                }
                if (entry && entry.video && !reducedMotion) {
                    const video = document.createElement('video');
                    video.className = 'exercise-dialog-media';
                    video.src = entry.video;
                    video.poster = entry.poster;
                    video.muted = true;
                    video.loop = true;
                    video.autoplay = true;
                    video.playsInline = true;
                    video.preload = 'none';
                    video.addEventListener('error', function () {
                        const image = document.createElement('img');
                        image.src = entry.anim || entry.gif || entry.poster;
                        image.alt = entry.alt || title + ' demonstration';
                        image.addEventListener('error', function () {
                            if (image.dataset.currentSource === 'anim' && entry.gif) {
                                image.dataset.currentSource = 'gif';
                                image.src = entry.gif;
                            } else if (image.dataset.currentSource !== 'poster' && entry.poster) {
                                image.dataset.currentSource = 'poster';
                                image.src = entry.poster;
                            } else {
                                image.remove();
                            }
                        });
                        image.dataset.currentSource = entry.anim ? 'anim' : entry.gif ? 'gif' : 'poster';
                        demo.replaceChildren(image);
                    }, { once: true });
                    demo.appendChild(video);
                    activeDialogMedia = video;
                    video.play().catch(function () {});
                } else if (entry && entry.anim || entry && entry.gif) {
                    const image = document.createElement('img');
                    const imageSource = reducedMotion ? entry.poster : (entry.anim || entry.gif || entry.poster);
                    image.src = imageSource;
                    image.alt = entry.alt || title + ' demonstration';
                    image.dataset.currentSource = imageSource === entry.anim
                        ? 'anim'
                        : imageSource === entry.gif ? 'gif' : 'poster';
                    image.addEventListener('error', function () {
                        if (image.dataset.currentSource === 'anim' && entry.gif) {
                            image.dataset.currentSource = 'gif';
                            image.src = entry.gif;
                        } else if (image.dataset.currentSource !== 'poster' && entry.poster) {
                            image.dataset.currentSource = 'poster';
                            image.src = entry.poster;
                        } else {
                            image.remove();
                        }
                    });
                    demo.appendChild(image);
                } else if (entry && Array.isArray(entry.frames) && entry.frames.length >= 2) {
                    const frames = entry.frames.slice(0, 2).map(function (source, index) {
                        const image = document.createElement('img');
                        image.src = source;
                        image.className = 'exercise-demo-frame' + (index === 0 ? ' is-active' : '');
                        image.alt = index === 0 ? (entry.alt || title + ' demonstration') : '';
                        image.setAttribute('aria-hidden', index === 0 ? 'false' : 'true');
                        demo.appendChild(image);
                        return image;
                    });
                    if (!reducedMotion) {
                        let activeFrame = 0;
                        activeDialogFrameTimer = window.setInterval(function () {
                            activeFrame = 1 - activeFrame;
                            frames.forEach(function (frame, index) {
                                frame.classList.toggle('is-active', index === activeFrame);
                                frame.setAttribute('aria-hidden', index === activeFrame ? 'false' : 'true');
                            });
                        }, 800);
                    }
                } else if (entry) {
                    const image = document.createElement('img');
                    image.src = entry.poster;
                    image.alt = entry.alt || title + ' demonstration';
                    demo.appendChild(image);
                } else {
                    const placeholder = document.createElement('div');
                    placeholder.className = 'exercise-demo-placeholder';
                    const text = document.createElement('span');
                    text.textContent = title;
                    placeholder.appendChild(text);
                    demo.appendChild(placeholder);
                }

                const stepsList = dialog.querySelector('[data-dialog-steps]');
                const planText = dialog.querySelector('[data-dialog-plan]');
                stepsList.replaceChildren();
                const steps = entry && Array.isArray(entry.steps) ? entry.steps.filter(Boolean) : [];
                if (steps.length) {
                    steps.forEach(function (step) {
                        const item = document.createElement('li');
                        item.textContent = step;
                        stepsList.appendChild(item);
                    });
                    stepsList.hidden = false;
                    planText.hidden = true;
                } else {
                    stepsList.hidden = true;
                    planText.textContent = 'Plan: ' + name;
                    planText.hidden = false;
                }
                const muscles = dialog.querySelector('[data-dialog-muscles]');
                const equipment = dialog.querySelector('[data-dialog-equipment]');
                const muscleNames = entry ? primaryMuscles(entry) : '';
                muscles.hidden = !muscleNames;
                muscles.querySelector('dd').textContent = muscleNames;
                const equipmentName = entry && entry.equipment ? entry.equipment : '';
                equipment.hidden = !equipmentName;
                equipment.querySelector('dd').textContent = equipmentName;
                dialog.showModal();
            }

            screen.querySelectorAll('[data-exercise-card]').forEach(function (card) {
                const entry = findMedia(card.dataset.exerciseName);
                setupDemo(card, entry);
                card.querySelector('[data-watch-video]').href = watchVideoUrl(card.dataset.exerciseName, entry);
                card.querySelector('[data-open-steps]').addEventListener('click', function () {
                    showDialog(card);
                });
            });

            if ('IntersectionObserver' in window) {
                demoObserver = new IntersectionObserver(function (entries) {
                    entries.forEach(function (item) {
                        if (item.isIntersecting) {
                            startDemo(item.target);
                        } else {
                            stopDemo(item.target);
                        }
                    });
                }, { rootMargin: '0px' });
                screen.querySelectorAll('[data-exercise-card]').forEach(function (card) {
                    if (findMedia(card.dataset.exerciseName)) {
                        demoObserver.observe(card);
                    }
                });
            } else if (!reducedMotion) {
                screen.querySelectorAll('[data-exercise-card]').forEach(startDemo);
            }

            dialog.querySelector('[data-close-dialog]').addEventListener('click', function () {
                dialog.close();
            });
            dialog.addEventListener('click', function (event) {
                if (event.target === dialog) {
                    dialog.close();
                }
            });
            dialog.addEventListener('keydown', function (event) {
                if (event.key === 'Escape') {
                    event.preventDefault();
                    dialog.close();
                }
            });
            dialog.addEventListener('close', function () {
                if (activeDialogFrameTimer) {
                    window.clearInterval(activeDialogFrameTimer);
                    activeDialogFrameTimer = null;
                }
                if (activeDialogMedia) {
                    activeDialogMedia.pause();
                    activeDialogMedia.removeAttribute('src');
                    activeDialogMedia.load();
                    activeDialogMedia = null;
                }
                dialogDemo.replaceChildren();
            });
        }).catch(function (error) {
            console.error('Exercise media mapping could not be loaded:', error);
        });
    }

    function initDietScreen(screen) {
        const forms = Array.from(screen.querySelectorAll('[data-meal-day-form]'));

        function updateMealCards(form) {
            form.querySelectorAll('[data-meal-slot]').forEach(function (slot) {
                slot.querySelectorAll('[data-meal-card]').forEach(function (card) {
                    const input = card.querySelector('[data-meal-option]');
                    const selected = input.checked;
                    input.dataset.mealSelected = selected ? 'true' : 'false';
                    card.classList.toggle('is-selected', selected);
                    card.querySelector('[data-meal-selected-badge]').hidden = !selected;
                    card.querySelector('[data-meal-choice-label]').textContent =
                        selected ? '✓ Selected' : 'Choose';
                });
            });
        }

        function updateMealSummary(form, savedData) {
            const summary = form.querySelector('[data-meal-summary]');
            const selected = Array.from(form.querySelectorAll('[data-meal-option]:checked'));
            const total = savedData
                ? Number(savedData.total_calories)
                : selected.reduce(function (sum, input) {
                    return sum + (Number(input.dataset.calories) || 0);
                }, 0);
            const mealsChosen = savedData ? Number(savedData.meals_chosen) : selected.length;
            const unknown = savedData
                ? Boolean(savedData.has_unknown_calories)
                : selected.some(function (input) { return !input.dataset.calories; });
            const target = savedData
                ? Number(savedData.target_calories)
                : Number(summary.dataset.targetCalories);
            const percent = target > 0 ? Math.min(100, Math.round(total / target * 100)) : 0;
            summary.querySelector('[data-meal-total]').textContent = String(total);
            summary.querySelector('[data-meal-count]').textContent = mealsChosen + ' / 4 meals chosen';
            const progress = summary.querySelector('[data-meal-progress]');
            progress.setAttribute('aria-valuenow', String(percent));
            progress.querySelector('span').style.width = percent + '%';
            summary.querySelector('[data-meal-remaining]').textContent = unknown
                ? 'Some selected options have no calorie estimate; totals show known estimates only.'
                : 'Calories are estimates.';
        }

        forms.forEach(function (form) {
            form.querySelectorAll('[data-meal-option]').forEach(function (input) {
                input.addEventListener('click', function (event) {
                    if (input.checked && input.dataset.mealSelected === 'true') {
                        event.preventDefault();
                        window.setTimeout(function () {
                            input.checked = false;
                            input.dispatchEvent(new Event('change', { bubbles: true }));
                        }, 0);
                    }
                });
                input.addEventListener('change', function () {
                    updateMealCards(form);
                    updateMealSummary(form);
                });
            });
            form.addEventListener('submit', function (event) {
                if (!window.fetch || !window.FormData) {
                    return;
                }
                event.preventDefault();
                if (!form.reportValidity()) {
                    return;
                }

                const button = form.querySelector('[data-meal-save-button]');
                const status = form.querySelector('[data-meal-save-status]');
                const csrfToken = form.querySelector('[name=csrfmiddlewaretoken]').value;
                button.disabled = true;
                status.textContent = 'Saving meals...';

                fetch(form.action, {
                    method: 'POST',
                    credentials: 'same-origin',
                    headers: {
                        'Accept': 'application/json',
                        'X-Requested-With': 'XMLHttpRequest',
                        'X-CSRFToken': csrfToken
                    },
                    body: new FormData(form)
                }).then(function (response) {
                    return response.json().then(function (data) {
                        if (!response.ok || !data.ok) {
                            throw new Error('Meal choices could not be saved.');
                        }
                        return data;
                    });
                }).then(function (data) {
                    updateMealSummary(form, data);
                    status.textContent = 'Meals saved.';
                }).catch(function (error) {
                    status.textContent = 'Could not save meals. Please try again.';
                    console.error('Meal choices could not be saved:', error);
                }).finally(function () {
                    button.disabled = false;
                });
            });
            updateMealCards(form);
            updateMealSummary(form);
        });

        const url = screen.dataset.mealMediaUrl;
        if (!url) {
            return;
        }
        loadJson(url).then(function (data) {
            const meals = data.meals || {};
            renderMealPhotoCredits(screen, meals);
            let mealObserver = null;

            function updateMealPhoto(photo, name) {
                photo.dataset.mealName = name;
                const image = photo.querySelector('[data-meal-image]');
                const placeholder = photo.querySelector('[data-meal-placeholder]');
                const entry = meals[name];
                image.hidden = true;
                image.removeAttribute('src');
                placeholder.hidden = false;
                image.onerror = function () {
                    image.hidden = true;
                    image.removeAttribute('src');
                    placeholder.hidden = false;
                };
                if (!entry || !entry.image) {
                    return;
                }
                image.alt = entry.alt;
                image.dataset.mediaSource = entry.image;
                if (!mealObserver || photo.closest('.diet-day-panel:not(.is-hidden)')) {
                    image.src = entry.image;
                    image.hidden = false;
                    placeholder.hidden = true;
                }
            }

            function setupMealPhoto(photo) {
                updateMealPhoto(photo, photo.dataset.mealName || '');
                if (mealObserver) {
                    mealObserver.observe(photo);
                }
            }

            if ('IntersectionObserver' in window) {
                mealObserver = new IntersectionObserver(function (entries) {
                    entries.forEach(function (item) {
                        if (!item.isIntersecting) {
                            return;
                        }
                        const image = item.target.querySelector('[data-meal-image]');
                        if (image && image.dataset.mediaSource && image.hidden) {
                            image.src = image.dataset.mediaSource;
                            image.hidden = false;
                            item.target.querySelector('[data-meal-placeholder]').hidden = true;
                        }
                    });
                }, { rootMargin: '80px' });
            }

            screen.querySelectorAll('[data-meal-photo]').forEach(setupMealPhoto);
        }).catch(function (error) {
            console.error('Meal media mapping could not be loaded:', error);
        });
    }

    document.querySelectorAll('.diet-screen').forEach(initDietScreen);

    function renderMealPhotoCredits(screen, meals) {
        const details = screen.querySelector('[data-meal-photo-credits]');
        if (!details) {
            return;
        }

        const list = details.querySelector('[data-meal-photo-credit-list]');
        const seenSources = new Set();
        Object.keys(meals).forEach(function (name) {
            const attribution = meals[name].attribution;
            if (!attribution || !attribution.source || seenSources.has(attribution.source)) {
                return;
            }
            seenSources.add(attribution.source);

            const item = document.createElement('li');
            item.appendChild(document.createTextNode(
                attribution.creator + '. "' + attribution.title + '" - '
            ));

            const license = document.createElement('a');
            license.href = attribution.license_url;
            license.target = '_blank';
            license.rel = 'noopener noreferrer';
            license.textContent = attribution.license;
            item.appendChild(license);
            item.appendChild(document.createTextNode(' | '));

            const source = document.createElement('a');
            source.href = attribution.source;
            source.target = '_blank';
            source.rel = 'noopener noreferrer';
            source.textContent = 'Source';
            item.appendChild(source);
            item.appendChild(document.createTextNode(
                ' (' + attribution.changes + ')'
            ));
            list.appendChild(item);
        });

        details.hidden = list.children.length === 0;
    }

    function initPlanOverviewThumbnails(screen) {
        const url = screen.dataset.exerciseMediaUrl;
        if (!url) {
            return;
        }
        loadJson(url).then(function (data) {
            const exercises = data.exercises || {};
            screen.querySelectorAll('[data-plan-exercise-thumb]').forEach(function (thumb) {
                const entry = exercises[exerciseSlug(thumb.dataset.exerciseName)];
                const image = thumb.querySelector('img');
                const placeholder = thumb.querySelector('[data-plan-exercise-placeholder]');
                if (!entry || !entry.poster) {
                    return;
                }
                image.alt = thumb.dataset.exerciseName + ' demonstration';
                image.src = entry.poster;
                image.hidden = false;
                if (placeholder) {
                    placeholder.hidden = true;
                }
                image.addEventListener('error', function () {
                    image.hidden = true;
                    image.removeAttribute('src');
                    if (placeholder) {
                        placeholder.hidden = false;
                    }
                }, { once: true });
            });
        }).catch(function (error) {
            console.error('Exercise media mapping could not be loaded:', error);
        });
    }

    document.querySelectorAll('.my-plan-overview').forEach(initPlanOverviewThumbnails);

    function initDashboardMealPhotos(screen) {
        const url = screen.dataset.mealMediaUrl;
        if (!url) {
            return;
        }
        loadJson(url).then(function (data) {
            const meals = data.meals || {};
            renderMealPhotoCredits(screen, meals);
            screen.querySelectorAll('[data-dashboard-meal-photo]').forEach(function (photo) {
                const entry = meals[photo.dataset.mealName];
                const image = photo.querySelector('[data-meal-image]');
                const placeholder = photo.querySelector('[data-meal-placeholder]');
                if (!entry || !entry.image) {
                    return;
                }
                image.alt = entry.alt;
                image.dataset.mediaSource = entry.image;
                image.onerror = function () {
                    image.hidden = true;
                    image.removeAttribute('src');
                    placeholder.hidden = false;
                };
                const showImage = function () {
                    image.src = image.dataset.mediaSource;
                    image.hidden = false;
                    placeholder.hidden = true;
                };
                if ('IntersectionObserver' in window) {
                    const observer = new IntersectionObserver(function (entries) {
                        entries.forEach(function (item) {
                            if (item.isIntersecting) {
                                showImage();
                                observer.disconnect();
                            }
                        });
                    }, { rootMargin: '40px' });
                    observer.observe(photo);
                } else {
                    showImage();
                }
            });
        }).catch(function (error) {
            console.error('Dashboard meal media mapping could not be loaded:', error);
        });
    }

    document.querySelectorAll('.dashboard-screen').forEach(initDashboardMealPhotos);
}());
