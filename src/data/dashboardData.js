export const INITIAL_USER_PROFILE = {
  fullName: 'Aarav Sharma',
  email: 'aarav.sharma@example.com',
  age: 28,
  gender: 'Male',
  height: 176,
  currentWeight: 78.4,
  targetWeight: 72.0,
  activityLevel: 'Moderately Active',
  fitnessGoal: 'Lose Weight',
}

export const INITIAL_TARGETS = {
  dailyCalories: 2150,
  protein: 150,
  carbs: 220,
  fat: 68,
  fiber: 32,
  waterLiters: 3.2,
  waterConsumedLiters: 2.3,
}

export const INITIAL_MEAL_LOG = {
  Breakfast: [
    {
      id: 'log-1',
      name: 'Rolled Oats Porridge',
      quantity: '60g dry + berries',
      calories: 308,
      protein: 10,
      carbs: 58,
      fat: 5,
    },
    {
      id: 'log-2',
      name: 'Boiled Whole Eggs',
      quantity: '2 large eggs',
      calories: 155,
      protein: 13,
      carbs: 1,
      fat: 11,
    },
  ],
  Lunch: [
    {
      id: 'log-3',
      name: 'Grilled Chicken Breast',
      quantity: '150g',
      calories: 248,
      protein: 46,
      carbs: 0,
      fat: 5,
    },
    {
      id: 'log-4',
      name: 'Cooked Brown Rice',
      quantity: '1 cup (195g)',
      calories: 216,
      protein: 5,
      carbs: 45,
      fat: 2,
    },
    {
      id: 'log-5',
      name: 'Steamed Broccoli & Beans',
      quantity: '180g',
      calories: 62,
      protein: 5,
      carbs: 12,
      fat: 1,
    },
  ],
  'Evening Snacks': [
    {
      id: 'log-6',
      name: 'Greek Yogurt (Plain, Low-Fat)',
      quantity: '170g cup',
      calories: 110,
      protein: 18,
      carbs: 6,
      fat: 2,
    },
    {
      id: 'log-7',
      name: 'Roasted Almonds',
      quantity: '28g',
      calories: 164,
      protein: 6,
      carbs: 6,
      fat: 14,
    },
  ],
  Dinner: [
    {
      id: 'log-8',
      name: 'Dal Tadka with 1 Roti',
      quantity: '1 bowl + 1 roti',
      calories: 295,
      protein: 13,
      carbs: 44,
      fat: 8,
    },
  ],
}

export const WEEKLY_CALORIE_DATA = [
  { day: 'Mon', calories: 2080, target: 2150, protein: 142, carbs: 210, fat: 64 },
  { day: 'Tue', calories: 2190, target: 2150, protein: 155, carbs: 225, fat: 68 },
  { day: 'Wed', calories: 1960, target: 2150, protein: 148, carbs: 192, fat: 60 },
  { day: 'Thu', calories: 2120, target: 2150, protein: 151, carbs: 215, fat: 65 },
  { day: 'Fri', calories: 2240, target: 2150, protein: 144, carbs: 238, fat: 72 },
  { day: 'Sat', calories: 2040, target: 2150, protein: 149, carbs: 205, fat: 62 },
  { day: 'Sun', calories: 1558, target: 2150, protein: 116, carbs: 172, fat: 48 },
]

export const WEIGHT_HISTORY_DATA = [
  { week: 'Week 1', date: 'Oct 20', weight: 81.2, caloriesAvg: 2280 },
  { week: 'Week 2', date: 'Oct 27', weight: 80.5, caloriesAvg: 2210 },
  { week: 'Week 3', date: 'Nov 03', weight: 80.1, caloriesAvg: 2180 },
  { week: 'Week 4', date: 'Nov 10', weight: 79.6, caloriesAvg: 2140 },
  { week: 'Week 5', date: 'Nov 17', weight: 79.0, caloriesAvg: 2110 },
  { week: 'Week 6', date: 'Nov 24', weight: 78.8, caloriesAvg: 2150 },
  { week: 'Week 7', date: 'Dec 01', weight: 78.4, caloriesAvg: 2090 },
]

export const CALORIE_PRESETS_BY_ACTIVITY = {
  Sedentary: { bmr: 1740, tdee: 2088, maintenance: 2090, deficit: 1590, surplus: 2390 },
  'Lightly Active': { bmr: 1740, tdee: 2392, maintenance: 2390, deficit: 1890, surplus: 2690 },
  'Moderately Active': { bmr: 1740, tdee: 2650, maintenance: 2650, deficit: 2150, surplus: 2950 },
  'Very Active': { bmr: 1740, tdee: 3000, maintenance: 3000, deficit: 2500, surplus: 3300 },
  'Extremely Active': { bmr: 1740, tdee: 3305, maintenance: 3305, deficit: 2805, surplus: 3605 },
}

export const REPORTS_DATA = {
  weekly: {
    periodLabel: 'Last 7 Days',
    avgCalories: 2027,
    avgProtein: 144,
    avgCarbs: 208,
    avgFat: 63,
    weightChange: -0.4,
    goalCompletion: 88,
    dailyBreakdown: [
      { label: 'Mon', calories: 2080, protein: 142, carbs: 210, fat: 64 },
      { label: 'Tue', calories: 2190, protein: 155, carbs: 225, fat: 68 },
      { label: 'Wed', calories: 1960, protein: 148, carbs: 192, fat: 60 },
      { label: 'Thu', calories: 2120, protein: 151, carbs: 215, fat: 65 },
      { label: 'Fri', calories: 2240, protein: 144, carbs: 238, fat: 72 },
      { label: 'Sat', calories: 2040, protein: 149, carbs: 205, fat: 62 },
      { label: 'Sun', calories: 1558, protein: 116, carbs: 172, fat: 48 },
    ],
  },
  monthly: {
    periodLabel: 'Last 30 Days',
    avgCalories: 2115,
    avgProtein: 148,
    avgCarbs: 214,
    avgFat: 66,
    weightChange: -1.8,
    goalCompletion: 91,
    dailyBreakdown: [
      { label: 'Week 1', calories: 2210, protein: 143, carbs: 228, fat: 70 },
      { label: 'Week 2', calories: 2140, protein: 149, carbs: 215, fat: 67 },
      { label: 'Week 3', calories: 2085, protein: 152, carbs: 207, fat: 64 },
      { label: 'Week 4', calories: 2027, protein: 148, carbs: 206, fat: 63 },
    ],
  },
}

