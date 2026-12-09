"""The metro areas shown as dots and ranked on the East Asia page: China's largest cities (with a spread across the
provinces, including the western capitals), Japan's, Korea's and Taiwan's largest, Hong Kong, Macau, Pyongyang and
Ulaanbaatar. (name, country, lat, lon) at the city centre; HK and MO are listed under their own codes."""
CITIES = [
    # China
    ("Shanghai", "CN", 31.230, 121.474), ("Beijing", "CN", 39.904, 116.407), ("Chongqing", "CN", 29.563, 106.551),
    ("Tianjin", "CN", 39.125, 117.190), ("Guangzhou", "CN", 23.129, 113.264), ("Shenzhen", "CN", 22.543, 114.058),
    ("Chengdu", "CN", 30.659, 104.066), ("Wuhan", "CN", 30.593, 114.305), ("Hangzhou", "CN", 30.274, 120.155),
    ("Xi'an", "CN", 34.341, 108.940), ("Nanjing", "CN", 32.060, 118.797), ("Shenyang", "CN", 41.806, 123.432),
    ("Harbin", "CN", 45.803, 126.535), ("Zhengzhou", "CN", 34.747, 113.625), ("Suzhou", "CN", 31.299, 120.585),
    ("Dongguan", "CN", 23.021, 113.752), ("Foshan", "CN", 23.022, 113.122), ("Qingdao", "CN", 36.067, 120.383),
    ("Jinan", "CN", 36.651, 117.121), ("Changsha", "CN", 28.228, 112.939), ("Dalian", "CN", 38.914, 121.615),
    ("Kunming", "CN", 25.038, 102.718), ("Hefei", "CN", 31.821, 117.227), ("Shijiazhuang", "CN", 38.042, 114.515),
    ("Changchun", "CN", 43.817, 125.324), ("Taiyuan", "CN", 37.870, 112.549), ("Xiamen", "CN", 24.480, 118.089),
    ("Fuzhou", "CN", 26.074, 119.296), ("Nanning", "CN", 22.817, 108.367), ("Ürümqi", "CN", 43.825, 87.617),
    ("Nanchang", "CN", 28.683, 115.858), ("Wuxi", "CN", 31.491, 120.312), ("Ningbo", "CN", 29.868, 121.544),
    ("Guiyang", "CN", 26.647, 106.630), ("Lanzhou", "CN", 36.061, 103.834), ("Hohhot", "CN", 40.842, 111.749),
    ("Baotou", "CN", 40.657, 109.840), ("Tangshan", "CN", 39.631, 118.180), ("Xuzhou", "CN", 34.262, 117.185),
    ("Linyi", "CN", 35.105, 118.356), ("Wenzhou", "CN", 27.994, 120.699), ("Shantou", "CN", 23.354, 116.682),
    ("Handan", "CN", 36.625, 114.539), ("Baoding", "CN", 38.874, 115.465), ("Luoyang", "CN", 34.620, 112.454),
    ("Yinchuan", "CN", 38.487, 106.231), ("Xining", "CN", 36.617, 101.778), ("Lhasa", "CN", 29.652, 91.172),
    ("Haikou", "CN", 20.044, 110.199), ("Kashgar", "CN", 39.470, 75.990),
    ("Hong Kong", "HK", 22.320, 114.170), ("Macau", "MO", 22.199, 113.544),
    # Japan
    ("Tokyo", "JP", 35.690, 139.692), ("Osaka", "JP", 34.694, 135.502), ("Nagoya", "JP", 35.181, 136.906),
    ("Yokohama", "JP", 35.444, 139.638), ("Fukuoka", "JP", 33.590, 130.402), ("Sapporo", "JP", 43.062, 141.354),
    ("Kobe", "JP", 34.690, 135.196), ("Kyoto", "JP", 35.012, 135.768), ("Sendai", "JP", 38.268, 140.870),
    ("Hiroshima", "JP", 34.385, 132.455), ("Kitakyushu", "JP", 33.883, 130.875), ("Niigata", "JP", 37.916, 139.036),
    ("Kumamoto", "JP", 32.803, 130.708), ("Naha", "JP", 26.212, 127.681),
    # Korea
    ("Seoul", "KR", 37.567, 126.978), ("Busan", "KR", 35.180, 129.075), ("Incheon", "KR", 37.456, 126.705),
    ("Daegu", "KR", 35.871, 128.602), ("Daejeon", "KR", 36.351, 127.385), ("Gwangju", "KR", 35.160, 126.852),
    ("Ulsan", "KR", 35.539, 129.311), ("Pyongyang", "KP", 39.039, 125.763),
    # Taiwan
    ("Taipei", "TW", 25.033, 121.565), ("Kaohsiung", "TW", 22.627, 120.301), ("Taichung", "TW", 24.148, 120.674),
    ("Tainan", "TW", 22.999, 120.227),
    # Mongolia
    ("Ulaanbaatar", "MN", 47.919, 106.918),
]
