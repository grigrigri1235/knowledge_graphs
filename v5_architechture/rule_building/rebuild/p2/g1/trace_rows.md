# G1 trace rows (fact id -> case ids)

Copied by the lead on 2026-12-19 from each case file's `## Trace` section (cases as of the Opus review).

## envload
F0.2 -> ENV-3, ENV-4, ENV-6, ENV-7, ENV-11, ENV-12, ENV-70, ENV-71, ENV-72, ENV-76, ENV-77, ENV-78, ENV-104, ENV-106
F1.1 -> ENV-1, ENV-2
F9.2 -> ENV-4, ENV-5
F6.96 -> ENV-21, ENV-22, ENV-24, ENV-31
F6.97 -> ENV-17, ENV-25, ENV-26, ENV-27, ENV-28, ENV-29, ENV-30, ENV-114
F6.98 -> ENV-8, ENV-9, ENV-10, ENV-13, ENV-14, ENV-15, ENV-16, ENV-17, ENV-18, ENV-19, ENV-23, ENV-28, ENV-32 to ENV-38, ENV-40 to ENV-52, ENV-63, ENV-64, ENV-66, ENV-73, ENV-74, ENV-107 to ENV-113
F6.94 (cited) -> ENV-79 to ENV-88, ENV-94, ENV-95, ENV-98, ENV-99
F6.33 (cited) -> ENV-89 to ENV-93, ENV-96, ENV-97, ENV-100 to ENV-103, ENV-115, ENV-118
G3.1 (cited) -> ENV-39, ENV-53 to ENV-56, ENV-58, ENV-59, ENV-61, ENV-62, ENV-65, ENV-67, ENV-69
G3.7 (cited) -> ENV-61

## ontology
F3.1 -> ONT-27, ONT-28, ONT-29, ONT-30, ONT-31, ONT-154, ONT-157, ONT-158 (+64 more), ONT-355
S11 / A1-X26 (contract, no fact) -> ONT-352, ONT-353, ONT-354
F3.2 -> ONT-1, ONT-2, ONT-3, ONT-4, ONT-5, ONT-6, ONT-7, ONT-8 (+21 more)
F3.5 -> ONT-55, ONT-56
F3.7 -> ONT-74, ONT-245, ONT-246, ONT-247, ONT-248
F3.8 -> ONT-57, ONT-58, ONT-59, ONT-60, ONT-61, ONT-62, ONT-76, ONT-77
F3.9 -> ONT-69, ONT-70, ONT-71, ONT-72, ONT-73, ONT-74, ONT-75
F3.10 -> ONT-32, ONT-33, ONT-34, ONT-35, ONT-36, ONT-37, ONT-38, ONT-39 (+20 more)
F3.20 -> ONT-140, ONT-141, ONT-142, ONT-143, ONT-144, ONT-145, ONT-146, ONT-147 (+6 more)
F3.21 -> ONT-163, ONT-164
F3.22 -> ONT-111, ONT-112, ONT-113, ONT-114, ONT-115, ONT-116, ONT-117, ONT-118 (+11 more)
F3.23 -> ONT-63, ONT-64, ONT-65, ONT-66, ONT-67, ONT-68, ONT-78, ONT-79
F3.26 -> ONT-104, ONT-105
F3.28 -> ONT-166, ONT-167, ONT-168, ONT-169, ONT-170, ONT-171, ONT-172
F3.29 -> ONT-196, ONT-197, ONT-198
F3.30 -> ONT-178, ONT-179, ONT-180, ONT-181, ONT-182, ONT-183, ONT-184
F3.32 -> ONT-81, ONT-82, ONT-83, ONT-84, ONT-85, ONT-86, ONT-87, ONT-88 (+10 more)
F3.33 -> ONT-102, ONT-103, ONT-106, ONT-107
F3.34 -> ONT-108, ONT-109, ONT-110
F3.35 -> ONT-99, ONT-100, ONT-101, ONT-107
F3.36 -> ONT-80, ONT-88, ONT-131
F3.40 -> ONT-41, ONT-188, ONT-189, ONT-351
F3.46 -> ONT-190, ONT-191, ONT-192, ONT-193, ONT-194, ONT-195
F3.61 -> ONT-185, ONT-186, ONT-187, ONT-200, ONT-201, ONT-202, ONT-203, ONT-204 (+3 more)
F3.62 -> ONT-207, ONT-208, ONT-209, ONT-210, ONT-211, ONT-212, ONT-213, ONT-214 (+1 more)
F3.90 -> ONT-130, ONT-131, ONT-132, ONT-133, ONT-134, ONT-135
F3.91 -> ONT-136, ONT-137, ONT-138
F3.95 -> ONT-220, ONT-221, ONT-222, ONT-294, ONT-295, ONT-296, ONT-297, ONT-298 (+4 more)
F3.96 -> ONT-223, ONT-224, ONT-225, ONT-226, ONT-227, ONT-228
F3.97 -> ONT-237, ONT-238, ONT-239, ONT-240, ONT-241, ONT-242, ONT-243, ONT-244 (+3 more)
F7.10 -> ONT-39, ONT-46, ONT-320, ONT-321, ONT-322, ONT-323, ONT-324, ONT-325 (+11 more)
F7.11 -> ONT-228, ONT-288, ONT-289, ONT-290, ONT-291, ONT-292, ONT-293, ONT-333 (+8 more)
F1.2 -> ONT-172, ONT-173, ONT-174, ONT-175, ONT-176, ONT-177, ONT-217, ONT-218 (+1 more)
F2.9 -> ONT-27, ONT-28, ONT-55, ONT-57
C3.1 -> ONT-59
C3.2 -> ONT-223
C3.8 -> ONT-121
F4.151 -> ONT-279, ONT-280, ONT-281, ONT-282, ONT-283
G3.10 -> ONT-123, ONT-125
G3.11 -> ONT-117, ONT-130
G3.18 -> ONT-99, ONT-101, ONT-104
G3.2 -> ONT-111, ONT-115
G3.7 -> ONT-95, ONT-98
G3.8 -> ONT-108, ONT-109

## backends
- F2.24 -> BAK-68 (B2: backend sees only key and request, any valid key works)
- F2.26 -> BAK-1..67, BAK-106..127 (removed: 32, 112) (B1, B3-B11, B18-B27 behaviors)
- F2.27 -> BAK-69..94 (removed: 95) (B12-B15)
- G8.1 (context, B16/B17) -> BAK-96..105 (removed: 104)
- F2.24 (B2 "three places only"; B3 "no module outside backends builds a client") -> none for the second half: a cross-module rule, tested in paid_gate/build, not here

## tagger
F3.47 -> TAG-1, TAG-2, TAG-3, TAG-7, TAG-34, TAG-125
F3.48 -> TAG-15, TAG-19, TAG-20, TAG-21, TAG-22, TAG-25, TAG-122, TAG-123
F3.49 -> TAG-26, TAG-27, TAG-28, TAG-29, TAG-30
F3.50 -> TAG-7, TAG-8
F3.51 -> TAG-23, TAG-24, TAG-31, TAG-32, TAG-33
F3.52 -> TAG-11, TAG-18, TAG-36
F3.53 -> TAG-16, TAG-18, TAG-36
F3.54 -> TAG-16, TAG-17
F3.59 -> TAG-43, TAG-44
F3.63 -> TAG-3, TAG-5, TAG-127, TAG-12, TAG-37, TAG-38, TAG-39, TAG-40, TAG-41, TAG-42, TAG-126
F3.64 -> TAG-6, TAG-49, TAG-69, TAG-103, TAG-106, TAG-107
F3.65 -> TAG-50, TAG-51
F3.66 -> TAG-1, TAG-14
F3.67 -> TAG-112, TAG-113, TAG-114, TAG-115, TAG-116, TAG-117
F3.68 -> TAG-60, TAG-61, TAG-62, TAG-63, TAG-64, TAG-65, TAG-66, TAG-67, TAG-111
F3.69 -> TAG-70, TAG-71, TAG-72, TAG-73, TAG-74
F3.70 -> TAG-75, TAG-76, TAG-77, TAG-105
F3.71 -> TAG-78, TAG-79, TAG-80, TAG-81, TAG-82
F3.72 -> TAG-83, TAG-84, TAG-89
F3.73 -> TAG-85, TAG-86, TAG-87, TAG-88
F3.74 -> TAG-68, TAG-74, TAG-90, TAG-104
F3.75 -> TAG-91, TAG-92, TAG-93, TAG-94, TAG-95, TAG-96
F3.76 -> TAG-8, TAG-9, TAG-10, TAG-23, TAG-24, TAG-26, TAG-31, TAG-33, TAG-35, TAG-70, TAG-75, TAG-97, TAG-98, TAG-108, TAG-109, TAG-110
F3.78 -> TAG-109, TAG-124
F3.80 -> TAG-45
F3.81 -> TAG-46
F3.82 -> TAG-47
F3.83 -> TAG-99, TAG-100, TAG-102
F2.4 -> TAG-3, TAG-12, TAG-13
F9.3 -> TAG-4
F7.58 -> TAG-101
F2.5 -> TAG-121 (context only)
C3.4 -> TAG-48
inputs (B15) -> TAG-52, TAG-53, TAG-55, TAG-57, TAG-58, TAG-59, TAG-127 (TAG-54, TAG-56 removed)
Note: facts F3.78/F3.59/C3.4 are cited in B lines; F3.55-F3.62, F3.77, F3.79 are not owned by this contract.

## stage0
(Generated from the fact column; lines marked `none` are written by hand.)
F3.3 -> ST0-1, ST0-25
F3.4 -> ST0-20
F3.6 -> ST0-25
F3.11 -> ST0-29
F3.12 -> ST0-2, ST0-30, ST0-36, ST0-145, ST0-146, ST0-147, ST0-148
F3.13 -> ST0-2, ST0-41, ST0-43
F3.14 -> ST0-2, ST0-5, ST0-45, ST0-47, ST0-48, ST0-49, ST0-50
F3.15 -> ST0-3, ST0-4, ST0-5, ST0-47, ST0-54, ST0-55, ST0-56, ST0-57
F3.16 -> ST0-3, ST0-50, ST0-51, ST0-52, ST0-53
F3.17 -> ST0-6, ST0-61, ST0-62, ST0-63
F3.18 -> ST0-63, ST0-64, ST0-65
F3.19 -> ST0-7, ST0-66, ST0-67, ST0-68, ST0-69, ST0-70, ST0-71, ST0-72, ST0-73
F3.24 -> ST0-8, ST0-9, ST0-34
F3.25 -> ST0-13, ST0-34
F3.27 -> ST0-13
F3.37 -> ST0-14, ST0-79, ST0-80, ST0-81, ST0-82, ST0-83, ST0-84
F3.38 -> ST0-14, ST0-15, ST0-85, ST0-86, ST0-87, ST0-88
F3.39 -> ST0-15, ST0-86, ST0-89, ST0-90
F3.41 -> ST0-16, ST0-91, ST0-92, ST0-98
F3.42 -> ST0-7, ST0-16, ST0-99, ST0-100
F3.43 -> ST0-16, ST0-92, ST0-93, ST0-94, ST0-95
F3.44 -> ST0-16, ST0-93, ST0-95
F3.45 -> ST0-96, ST0-97, ST0-98
F3.55 -> ST0-8, ST0-101
F3.56 -> ST0-10, ST0-108, ST0-109, ST0-110, ST0-111, ST0-112, ST0-113, ST0-114, ST0-115, ST0-117, ST0-118, ST0-120, ST0-122, ST0-123, ST0-127
F3.57 -> ST0-11, ST0-128, ST0-129, ST0-130
F3.58 -> ST0-12, ST0-103, ST0-104, ST0-105, ST0-106, ST0-116, ST0-131, ST0-134, ST0-151
F3.59 -> ST0-10, ST0-11, ST0-12, ST0-105, ST0-108, ST0-128, ST0-129, ST0-133, ST0-151
F3.60 -> ST0-17, ST0-139, ST0-140, ST0-141, ST0-142, ST0-143, ST0-144
F3.77 -> ST0-27, ST0-34, ST0-35, ST0-135, ST0-136, ST0-138
F3.84 -> ST0-31
F3.85 -> ST0-24
F3.86 -> ST0-23
F3.87 -> ST0-20, ST0-108
F3.88 -> ST0-21
F3.89 -> ST0-22
F3.92 -> ST0-19, ST0-76, ST0-77
F3.93 -> ST0-19, ST0-24, ST0-32
F3.94 -> ST0-24, ST0-32
F7.48 -> ST0-102, ST0-107, ST0-116, ST0-131
F0.3 -> ST0-29
F2.6 -> ST0-29, ST0-33
F2.7 -> ST0-24, ST0-32
F2.8 -> ST0-8
F2.10 -> ST0-25
F2.45 -> ST0-24, ST0-32
F9.1 -> ST0-33
C3.1 -> ST0-25 (also touched)
C3.3 -> ST0-21 (also touched)
C3.5 -> ST0-85, ST0-86 (also touched)
C3.6 -> ST0-113, ST0-121, ST0-123, ST0-124, ST0-125 (also touched)
C3.8 -> ST0-45 (also touched)
F3.1 -> ST0-1 (also touched)
F3.10 -> ST0-26, ST0-28 (also touched)
F3.2 -> ST0-1 (also touched)
F3.20 -> ST0-4, ST0-54, ST0-58, ST0-59, ST0-87 (also touched)
F3.21 -> ST0-43, ST0-45, ST0-46 (also touched)
F3.22 -> ST0-41, ST0-42, ST0-44 (also touched)
F3.23 -> ST0-42 (also touched)
F3.26 -> ST0-13, ST0-38, ST0-39 (also touched)
F3.32 -> ST0-37, ST0-38 (also touched)
F3.33 -> ST0-39 (also touched)
F3.34 -> ST0-40 (also touched)
F3.35 -> ST0-40 (also touched)
F3.36 -> ST0-74 (also touched)
F3.40 -> ST0-18 (also touched)
F3.46 -> ST0-18, ST0-26 (also touched)
F3.50 -> ST0-134 (also touched)
F3.52 -> ST0-133, ST0-134 (also touched)
F3.53 -> ST0-101 (also touched)
F3.54 -> ST0-102, ST0-107 (also touched)
F3.61 -> ST0-128, ST0-132 (also touched)
F3.7 -> ST0-28 (also touched)
F3.76 -> ST0-27, ST0-137 (also touched)
F3.79 -> ST0-27, ST0-137 (also touched)
F3.8 -> ST0-25 (also touched)
F3.90 -> ST0-74 (also touched)
F3.91 -> ST0-75, ST0-77, ST0-153 (also touched)
F3.19 (review) -> ST0-154; F3.60 (review) -> ST0-154; F3.33, F3.26, G3.18 (review) -> ST0-152 (blocked)
G3.1 -> ST0-79, ST0-145, ST0-149, ST0-150 (also touched)
G3.10 -> ST0-42, ST0-45, ST0-46 (also touched)
G3.11 -> ST0-37, ST0-44, ST0-74 (also touched)
G3.14 -> ST0-118, ST0-119, ST0-126 (also touched)
G3.15 -> ST0-91, ST0-92, ST0-142 (also touched)
G3.16 -> ST0-139, ST0-140, ST0-143 (also touched)
G3.17 -> ST0-1 (also touched)
G3.18 -> ST0-39, ST0-40 (also touched)
G3.19 -> ST0-136 (also touched)
G3.2 -> ST0-41 (also touched)
G3.3 -> ST0-3, ST0-51, ST0-53 (also touched)
G3.4 -> ST0-66, ST0-67, ST0-68, ST0-69, ST0-70, ST0-71, ST0-73 (also touched)
G3.5 -> ST0-4, ST0-58, ST0-59 (also touched)
G3.7 -> ST0-19, ST0-30, ST0-48, ST0-57, ST0-60, ST0-84 (also touched)
G3.8 -> ST0-40 (also touched)
G3.9 -> ST0-21 (also touched)

## splitter
F4.1 -> SPL-1, SPL-2, SPL-3, SPL-4, SPL-5, SPL-6, SPL-7, SPL-8, SPL-9, SPL-10
F4.2 -> SPL-9, SPL-13, SPL-16, SPL-17, SPL-18, SPL-19, SPL-20, SPL-21, SPL-22, SPL-23, SPL-24, SPL-25, SPL-26, SPL-27
F4.3 -> SPL-15, SPL-24, SPL-29, SPL-30, SPL-31, SPL-32, SPL-33, SPL-34, SPL-105
F4.4 -> SPL-14, SPL-15
F4.5 -> SPL-12, SPL-83, SPL-84, SPL-85
F4.6 -> SPL-23, SPL-34 to SPL-47 (SPL-48 removed), SPL-54 to SPL-60, SPL-104, SPL-128, SPL-129
F4.7 -> SPL-61 to SPL-81, SPL-127
F4.8 -> SPL-11, SPL-12, SPL-27, SPL-28, SPL-126
F4.9 -> SPL-94 to SPL-103
F4.10 -> SPL-49, SPL-50, SPL-51, SPL-52, SPL-53, SPL-97, SPL-126
F4.11 -> SPL-71, SPL-82
F2.11 -> SPL-7, SPL-86 to SPL-93, SPL-106 to SPL-125
G4.1 (cited by B15/B16) -> SPL-86, SPL-106, SPL-107, SPL-108, SPL-109
G4.14 (cited by B1/B8/B9) -> SPL-72, SPL-76, SPL-77, SPL-127
G5.11, G4.4 (cited by B19) -> SPL-115, SPL-116 (format only)

## draft
F4.15 -> DRF-39, DRF-42, DRF-44, DRF-48, DRF-259
F4.17 -> DRF-1, DRF-2, DRF-5
F4.18 -> DRF-42, DRF-43, DRF-45, DRF-46, DRF-47
F4.19 -> DRF-17, DRF-20, DRF-21
F4.20 -> DRF-22, DRF-23, DRF-24
F4.21 -> DRF-6, DRF-7, DRF-8, DRF-9, DRF-10, DRF-11, DRF-12, DRF-13, DRF-260, DRF-261
F4.22 -> DRF-66, DRF-67
F4.23 -> DRF-68, DRF-69, DRF-70
F4.24 -> DRF-71, DRF-72, DRF-73, DRF-198, DRF-199, DRF-200, DRF-222, DRF-262, DRF-263
F4.25 -> DRF-74, DRF-75, DRF-76, DRF-77
F4.26 -> DRF-94, DRF-95
F4.29 -> DRF-79, DRF-82
F4.30 -> DRF-84, DRF-86, DRF-90, DRF-91
F4.31 -> DRF-92, DRF-93
F4.32 -> DRF-112, DRF-113, DRF-114, DRF-115, DRF-207
F4.33 -> DRF-85, DRF-91, DRF-87, DRF-88, DRF-89
F4.34 -> DRF-55, DRF-56, DRF-57, DRF-60, DRF-61
F4.35 -> DRF-185, DRF-186, DRF-187, DRF-188, DRF-189, DRF-190, DRF-191, DRF-224
F4.36 -> DRF-12, DRF-23, DRF-116, DRF-117
F4.37 -> DRF-118, DRF-119, DRF-132, DRF-264
F4.38 -> DRF-120, DRF-121, DRF-264
F4.39 -> DRF-122, DRF-264
F4.40 -> DRF-123
F4.41 -> DRF-124, DRF-125, DRF-126, DRF-127, DRF-128, DRF-129
F4.42 -> DRF-130, DRF-131, DRF-183
F4.43 -> DRF-136, DRF-138
F4.44 -> DRF-152, DRF-153, DRF-154, DRF-155, DRF-156, DRF-157, DRF-215, DRF-216
F4.45 -> DRF-158, DRF-159, DRF-160, DRF-162, DRF-163
F4.46 -> DRF-49, DRF-50, DRF-51, DRF-265
F4.47 -> DRF-57, DRF-58, DRF-62, DRF-63, DRF-64, DRF-65
F4.48 -> DRF-204, DRF-268, DRF-208, DRF-210, DRF-211
F4.49 -> DRF-144, DRF-145, DRF-146, DRF-148, DRF-149, DRF-150
F4.50 -> DRF-205, DRF-206, DRF-212, DRF-213, DRF-214
F4.51 -> DRF-196, DRF-269, DRF-197, DRF-198, DRF-201, DRF-202, DRF-217, DRF-218, DRF-221, DRF-223, DRF-225, DRF-239, DRF-240, DRF-241, DRF-244, DRF-248
F4.52 -> DRF-31, DRF-32, DRF-33, DRF-34, DRF-35, DRF-36, DRF-37, DRF-254, DRF-255, DRF-256, DRF-257
F4.53 -> DRF-25, DRF-26, DRF-29, DRF-30
F4.54 -> DRF-14, DRF-267, DRF-15, DRF-16, DRF-18, DRF-19, DRF-31, DRF-37
F4.55 -> DRF-26, DRF-27, DRF-28
F4.61 -> DRF-38, DRF-199, DRF-203, DRF-242, DRF-259
F4.102 -> DRF-95, DRF-96, DRF-97, DRF-98, DRF-99, DRF-103
F4.103 -> DRF-100, DRF-101, DRF-102, DRF-104, DRF-105, DRF-106, DRF-107, DRF-108, DRF-109, DRF-110
F4.104 -> DRF-111
F7.1 -> DRF-139, DRF-140, DRF-143
F7.2 -> DRF-136
F7.3 -> DRF-167, DRF-179, DRF-180, DRF-181, DRF-193
F7.4 -> DRF-182, DRF-184
F7.5 -> DRF-183
F7.6 -> DRF-171, DRF-172, DRF-173, DRF-174, DRF-178, DRF-227
F7.7 -> DRF-175, DRF-176, DRF-177, DRF-178, DRF-228
F6.87 -> DRF-179
F2.12 -> DRF-51
F2.15 -> DRF-2, DRF-3, DRF-4
F4.56, F4.57, F4.58, F4.59, F4.60 -> F4.57 used in DRF-188 only; others none: context only (airline example data for formula and draft_checks)
A2 -> DRF-132, DRF-133, DRF-134, DRF-135 (extra id cited by the contract)
A2-X11 -> DRF-193 (extra id cited by the contract)
A2-X12 -> DRF-186 (extra id cited by the contract)
A2-X14 -> DRF-232 (extra id cited by the contract)
A2-X5 -> DRF-219, DRF-220 (extra id cited by the contract)
A2-X6 -> DRF-253 (extra id cited by the contract)
A2-X8 -> DRF-250 (extra id cited by the contract)
B14 -> DRF-235 (extra id cited by the contract)
C3.1 -> DRF-59 (extra id cited by the contract)
C4.1 -> DRF-185 (extra id cited by the contract)
C4.2 -> DRF-139, DRF-141, DRF-142, DRF-192 (extra id cited by the contract)
C7.5 -> DRF-165, DRF-166, DRF-168, DRF-169, DRF-170, DRF-194, DRF-195, DRF-226 (extra id cited by the contract)
F4.109 -> DRF-160, DRF-161 (extra id cited by the contract)
F4.152 -> DRF-185, DRF-209, DRF-210 (extra id cited by the contract)
F4.27 -> DRF-80, DRF-81, DRF-82 (extra id cited by the contract)
F4.28 -> DRF-78, DRF-83 (extra id cited by the contract)
F4.62 -> DRF-258 (extra id cited by the contract)
F4.66 -> DRF-229, DRF-236 (extra id cited by the contract)
F7.9 -> DRF-229, DRF-230, DRF-231, DRF-237, DRF-238 (extra id cited by the contract)
G4.10 -> DRF-59 (extra id cited by the contract)
G4.15 -> DRF-66 (extra id cited by the contract)
G4.2 -> DRF-147 (extra id cited by the contract)
G4.7 -> DRF-15, DRF-16, DRF-19 (extra id cited by the contract)
G4.8 -> DRF-52, DRF-53, DRF-54 (extra id cited by the contract)
S10 -> DRF-249, DRF-250, DRF-251 (extra id cited by the contract)
S14 -> DRF-245 (extra id cited by the contract)
S22 -> DRF-233, DRF-234 (extra id cited by the contract)
S28 -> DRF-197 (extra id cited by the contract)
S30 -> DRF-40, DRF-266, DRF-41, DRF-164, DRF-233, DRF-235, DRF-243, DRF-246, DRF-252, DRF-253 (extra id cited by the contract)
U10 -> DRF-136, DRF-137 (extra id cited by the contract)
X.6 -> DRF-134, DRF-135 (extra id cited by the contract)

## draft_checks
F4.62 -> DC-17, DC-18, DC-20, AR-16, FT-26
F4.65 -> CK-2, CK-3, CK-18
F4.66 -> FT-1, DC-16, CK-18
F4.108 -> SK-4
F4.130 -> DC-1, DC-13, DC-14, DC-15
F4.131 -> FT-5
F4.132 -> FT-6, FT-7, CK-6, CK-7
F4.133 -> FK-1, FT-2, FC-1..FC-13, FC-35
F4.134 -> FC-14..FC-17
F4.135 -> FK-4, FK-5, FC-18..FC-21, IR-1..IR-10
F4.136 -> FK-13, FK-14, FC-22..FC-26, IR-5
F4.137 -> FK-2, FK-3, FK-16, SK-9
F4.138 -> FK-7..FK-12, FC-27..FC-30
F4.139 -> FK-10, FK-15, FC-11, FC-31..FC-34, FC-36
F4.142 -> FK-6, HO-2, FC-29
F4.143 -> AR-1..AR-3, AR-8..AR-12
F4.144 -> AR-2, AR-4..AR-7
F4.145 -> DC-18, AR-13..AR-17
F4.146 -> DC-13, DC-14, AR-18
F4.148 -> SK-12
F4.149 -> SK-1, SK-2, SK-4, SK-5, SK-16
F4.150 -> SK-6, SK-7, SK-8, SK-14
F4.152 -> CK-4, CK-5
F4.155 -> HO-1
F7.8 -> CK-11, CK-16, CK-17, OU-10
F7.9 -> FT-1..FT-5, CK-8, CK-9, CK-10, DC-16, OU-7
F7.15 -> FT-32, FT-36, FT-37, FT-38
F7.16 -> FT-39..FT-42
F7.19 -> FT-28, FT-29, FT-31, FT-32, FT-33
F7.21 -> FT-22..FT-25, FT-27
F7.22 -> FT-22
F7.23 -> FT-34, FT-35, AR-12, OU-11
F7.24 -> FT-10..FT-15
F7.25 -> FT-8, FT-9, FT-20
F7.26 -> FT-18
F7.31 -> FT-19, FT-20, FT-21
F7.32 -> FT-27
F7.51 -> SK-1, SK-9, SK-10, SK-11
F7.52 -> SK-2, OU-4
F7.65 -> HO-1, HO-2
F6.65 -> CK-11..CK-15
F0.4 -> FT-28, FT-30, FT-43
F0.5 -> FT-1..FT-5 (a part that fails a check becomes a stub)
F2.25 -> FT-9, FT-30, FT-33, FT-43

## stage1
F4.12 -> S1-3, S1-4, S1-80, S1-100, S1-130, S1-140, S1-141, S1-142, S1-143, S1-150, S1-151, S1-153, S1-154, S1-155, S1-156
F4.13 -> S1-1, S1-2, S1-5, S1-12, S1-13, S1-16, S1-17, S1-20, S1-55, S1-66, S1-156, S1-157
F4.14 -> S1-91, S1-92, S1-102, S1-125, S1-126, S1-127
F4.19 -> S1-103
F4.20 -> S1-81, S1-104
F4.63 -> S1-105, S1-106, S1-107
F4.95 -> S1-114
F4.96 -> S1-116
F4.97 -> S1-116
F4.101 -> S1-111, S1-112, S1-117, S1-118, S1-120
F4.124 -> S1-122
F4.125 -> S1-122
F4.126 -> S1-122
F4.140 -> S1-114
F4.141 -> S1-114, S1-115
F4.147 -> S1-121
F4.154 -> S1-121
F4.156 -> S1-9, S1-10, S1-11, S1-19, S1-46, S1-47, S1-48, S1-49, S1-52, S1-53, S1-54
F4.157 -> S1-30, S1-43, S1-44
F4.158 -> S1-60, S1-61, S1-63, S1-64, S1-65, S1-66
F4.159 -> S1-67, S1-68, S1-69, S1-70, S1-71
F4.160 -> S1-71, S1-72, S1-73
F4.161 -> S1-62, S1-74, S1-75, S1-76
F7.27 -> S1-22, S1-23, S1-30..S1-42, S1-46, S1-50, S1-51, S1-56, S1-57
F7.29 -> S1-14, S1-15, S1-18, S1-35, S1-38, S1-45
F7.54 -> S1-123
F7.55 -> S1-123
F7.56 -> S1-21
F7.57 -> S1-123, S1-124, S1-128
F7.59 -> S1-114, S1-128, S1-129
F7.60 -> S1-121
F7.61 -> S1-122
F7.62 -> S1-116
F7.63 -> S1-116
F7.66 -> S1-24, S1-82..S1-90
F0.8 -> S1-21, S1-128
F2.13 -> S1-1, S1-3, S1-7, S1-100, S1-155
F2.14 -> S1-12, S1-14, S1-15
F4.19, F4.20, G4.1, G4.4, G4.5, G4.10, G7.6, G7.8, F7.31 (not owned, cited) -> see rows above
F4.160 backend refusal (B18) -> none: backend adapter, not testable at the stage 1 interface (S1-77)
F7.24, F7.21, F4.152 (draft_checks/draft, cited) -> S1-50, S1-51, S1-157
