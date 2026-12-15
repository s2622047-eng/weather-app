
import flet as ft
import requests
from pathlib import Path

# 地域データを取得
area_url = "https://www.jma.go.jp/bosai/common/const/area.json"
area_json = requests.get(area_url, timeout=10).json()

# 週間予報の地域データを取得
week_url = "https://www.jma.go.jp/bosai/forecast/const/week_area.json"
week_json = requests.get(week_url, timeout=10).json()

# 特別な取得先が必要な地域
special_areas = {
    "014030": {
        "forecast": "014100",
        "week": "014000",
        "amedas": None
    }
}

# 天気コードと日本語の説明
weather_names = {
    "100": "晴",
    "101": "晴時々曇",
    "102": "晴一時雨",
    "103": "晴時々雨",
    "104": "晴一時雪",
    "110": "晴後時々曇",
    "111": "晴後曇",
    "112": "晴後一時雨",
    "115": "晴後雨",
    "200": "曇",
    "201": "曇時々晴",
    "202": "曇一時雨",
    "203": "曇時々雨",
    "204": "曇一時雪",
    "206": "曇時々雪",
    "207": "曇一時雪",
    "210": "曇後時々晴",
    "211": "曇後晴",
    "212": "曇後一時雨",
    "215": "曇後雨",
    "270": "曇時々雪",
    "281": "曇後雪か雨",
    "300": "雨",
    "301": "雨時々晴",
    "302": "雨時々曇",
    "303": "雨時々雪",
    "308": "大雨",
    "311": "雨後晴",
    "313": "雨後曇",
    "314": "雨後雪",
    "400": "雪",
    "401": "雪時々晴",
    "402": "雪時々曇",
    "403": "雪時々雨",
    "406": "大雪",
    "411": "雪後晴",
    "413": "雪後曇",
    "414": "雪後雨"
}


def get_weather_name(code):
    return weather_names.get(code, "天気予報")


def main(page: ft.Page):
    page.title = "天気予報アプリ"
    page.padding = 0
    page.theme_mode = ft.ThemeMode.LIGHT

    selected_text = ft.Text(
        "地域を選択してください",
        size=22,
        weight=ft.FontWeight.BOLD,
        color="#333333"
    )

    code_text = ft.Text(
        "",
        color="#555555",
        size=12
    )

    weather_area = ft.Container(
        expand=True,
        bgcolor="#B5C3CB",
        padding=20
    )

    def select_area(code, name):
        selected_text.value = name
        code_text.value = "地域コード：" + code

        weather_area.content = ft.Text(
            "天気予報を取得しています...",
            size=15,
            color="#555555"
        )
        page.update()

        try:
            # 地域ごとの取得先を設定
            if code in special_areas:
                setting = special_areas[code]
                forecast_code = setting["forecast"]
                week_code = setting["week"]
                amedas_code = setting["amedas"]
            else:
                forecast_code = code
                week_code = None
                amedas_code = None

            # 気象庁から天気予報を取得
            weather_url = (
                "https://www.jma.go.jp/bosai/forecast/data/forecast/"
                + forecast_code + ".json"
            )

            response = requests.get(weather_url, timeout=10)
            response.raise_for_status()
            forecast_json = response.json()

            # 週間予報は2番目のデータ [1]
            if len(forecast_json) < 2:
                raise ValueError("週間予報データがありません。")

            weekly_data = forecast_json[1]

            weekly_weather = weekly_data["timeSeries"][0]
            weekly_temperature = weekly_data["timeSeries"][1]

            # 週間予報の地域コード一覧
            available_codes = [
                area["area"]["code"]
                for area in weekly_weather["areas"]
            ]

            # 通常の地域は対応するコードを自動で探す
            if code not in special_areas:
                week_areas = week_json.get(code, [])

                week_info = next(
                    (
                        area for area in week_areas
                        if area["week"] in available_codes
                    ),
                    None
                )

                if week_info is None:
                    raise ValueError(
                        "週間予報に対応する地域コードがありません。"
                    )

                week_code = week_info["week"]
                amedas_code = week_info["amedas"]

            # 選択した地域の天気を探す
            weather_data = next(
                (
                    area for area in weekly_weather["areas"]
                    if area["area"]["code"] == week_code
                ),
                None
            )

            if weather_data is None:
                raise ValueError(
                    "選択した地域の週間天気データがありません。"
                )

            # 気温データを探す
            temperature_data = None

            if amedas_code is not None:
                temperature_data = next(
                    (
                        area for area in weekly_temperature["areas"]
                        if area["area"]["code"] == amedas_code
                    ),
                    None
                )

            # 7日分の日付と天気を取得
            dates = weekly_weather["timeDefines"]
            weather_codes = weather_data["weatherCodes"]

            if len(dates) < 7 or len(weather_codes) < 7:
                raise ValueError(
                    "週間予報の7日分のデータが取得できません。"
                )

            # 気温データ
            if temperature_data is not None:
                max_temps = temperature_data.get("tempsMax", [])
                min_temps = temperature_data.get("tempsMin", [])
            else:
                max_temps = []
                min_temps = []

            cards = []

            # 必ず7日分のカードを作成
            for i in range(7):
                date = dates[i][:10]
                weather_code = weather_codes[i]

                weather_name = get_weather_name(weather_code)

                # アイコンファイルを確認
                icon_path = Path(
                    "src/assets/weather/" + weather_code + ".svg"
                )

                if not icon_path.exists():
                    weather_code = weather_code[0] + "00"

                icon_src = "weather/" + weather_code + ".svg"

                # 最高気温
                max_temp = (
                    str(max_temps[i])
                    if i < len(max_temps) and max_temps[i] != ""
                    else "--"
                )

                # 最低気温
                min_temp = (
                    str(min_temps[i])
                    if i < len(min_temps) and min_temps[i] != ""
                    else "--"
                )

                # 1日分のカード
                card = ft.Container(
                    content=ft.Column(
                        [
                            ft.Text(
                                date,
                                size=12,
                                color="#555555",
                                weight=ft.FontWeight.BOLD
                            ),
                            ft.Image(
                                src=icon_src,
                                width=100,
                                height=100
                            ),
                            ft.Text(
                                weather_name,
                                size=13,
                                color="#333333",
                                weight=ft.FontWeight.BOLD,
                                text_align=ft.TextAlign.CENTER
                            ),
                            ft.Row(
                                [
                                    ft.Text(
                                        max_temp + "℃",
                                        size=14,
                                        color="#E05252",
                                        weight=ft.FontWeight.BOLD
                                    ),
                                    ft.Text(
                                        "/",
                                        size=13,
                                        color="#555555"
                                    ),
                                    ft.Text(
                                        min_temp + "℃",
                                        size=14,
                                        color="#3984C6",
                                        weight=ft.FontWeight.BOLD
                                    )
                                ],
                                alignment=ft.MainAxisAlignment.CENTER,
                                spacing=3
                            )
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=8
                    ),
                    bgcolor="#FFFFFF",
                    padding=12,
                    border_radius=12,
                    width=150,
                    height=220
                )

                cards.append(card)

            # 7日分を折り返して表示
            weather_area.content = ft.Column(
                [
                    selected_text,
                    code_text,
                    ft.Text(
                        "週間天気予報（7日間）",
                        size=15,
                        color="#333333",
                        weight=ft.FontWeight.BOLD
                    ),
                    ft.Row(
                        cards,
                        spacing=10,
                        run_spacing=10,
                        wrap=True
                    )
                ],
                spacing=15,
                scroll=ft.ScrollMode.AUTO
            )

        except Exception as e:
            weather_area.content = ft.Column(
                [
                    selected_text,
                    code_text,
                    ft.Text(
                        "天気予報を取得できませんでした。",
                        color="#D32F2F",
                        size=15
                    ),
                    ft.Text(
                        str(e),
                        color="#555555",
                        size=11
                    )
                ],
                spacing=10
            )

        page.update()

    # 地域一覧を作成
    area_list = []

    for code, area in area_json["offices"].items():
        area_list.append(
            ft.ListTile(
                title=ft.Text(
                    area["name"],
                    color="#FFFFFF",
                    size=14
                ),
                subtitle=ft.Text(
                    code,
                    color="#DCE5EA",
                    size=11
                ),
                on_click=lambda e, c=code, n=area["name"]:
                    select_area(c, n)
            )
        )

    # ヘッダー
    header = ft.Container(
        content=ft.Row(
            [
                ft.Text("☀", size=25, color="#FFFFFF"),
                ft.Text(
                    "天気予報",
                    size=22,
                    color="#FFFFFF",
                    weight=ft.FontWeight.BOLD
                )
            ],
            spacing=15
        ),
        bgcolor="#35218D",
        padding=15
    )

    # 左側の地域一覧
    sidebar = ft.Container(
        content=ft.Column(
            [
                ft.Text(
                    "地域を選択",
                    color="#FFFFFF",
                    size=14,
                    weight=ft.FontWeight.BOLD
                ),
                ft.ListView(
                    controls=area_list,
                    expand=True,
                    spacing=0
                )
            ],
            expand=True,
            spacing=10
        ),
        width=220,
        bgcolor="#657D8B",
        padding=12
    )

    # 右側の天気表示
    weather_area.content = ft.Column(
        [
            selected_text,
            code_text,
            ft.Container(
                content=ft.Text(
                    "地域を選択すると、ここに天気予報が表示されます。",
                    color="#777777",
                    size=14
                ),
                bgcolor="#FFFFFF",
                padding=25,
                border_radius=10
            )
        ],
        spacing=15
    )

    page.add(
        ft.Column(
            [
                header,
                ft.Row(
                    [
                        sidebar,
                        weather_area
                    ],
                    expand=True,
                    spacing=0
                )
            ],
            expand=True,
            spacing=0
        )
    )


ft.run(main, assets_dir="src/assets")
