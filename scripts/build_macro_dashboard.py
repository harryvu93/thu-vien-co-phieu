import html
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw_yf"
RES_DIR = ROOT / "data" / "research"
CHAT_INDEX_PATH = ROOT / "data" / "chat_index.json"
ORIG12_PATH = ROOT / "data" / "orig_12_nvda_metrics.json"
PRICES_PATH = ROOT / "data" / "prices.json"
MATRIX_OUT = ROOT / "data" / "macro_matrix.json"
MACRO_DIR = ROOT / "macro"
MACRO_DIR.mkdir(parents=True, exist_ok=True)
MACRO_HTML_OUT = MACRO_DIR / "index.html"

SCENARIOS = [
    {
        "id": "fed_hike",
        "short": "Fed Tăng Lãi suất",
        "title": "Fed Tăng Lãi suất / Neo Cao ('Higher for Longer')",
        "badge": "Lãi suất & Tín dụng",
        "summary": "Lãi suất điều hành neo cao hoặc tăng thêm 50-100 bps đẩy WACC tăng, nén bội số P/E cổ phiếu tăng trưởng chưa có dòng tiền và tăng chi phí lãi vay nhóm đòn bẩy cao; đồng thời mở rộng biên lãi ròng (NIM) ngân hàng, lợi suất danh mục dự trữ (float/USDC) và thưởng cho doanh nghiệp tiền mặt ròng khổng lồ.",
        "dalio_lens": "Trong máy kinh tế Ray Dalio, thắt chặt tiền tệ chuyển thu nhập từ con nợ/tài sản kỳ hạn dài sang chủ nợ tiền mặt và ngân hàng nắm CASA giá rẻ.",
    },
    {
        "id": "fed_cut",
        "short": "Fed Hạ Lãi suất",
        "title": "Fed Hạ Lãi suất & Nới lỏng Tín dụng",
        "badge": "Nới lỏng Tiền tệ",
        "summary": "Chu kỳ cắt giảm lãi suất hạ chi phí vốn (WACC), kích hoạt tái cấp vốn nợ rẻ, phục hồi cầu mua nhà/ô tô trả góp, du lịch và đẩy giá vàng/kim loại quý; ngược lại bào mòn trực tiếp thu nhập lãi dự trữ của sàn giao dịch/môi giới giữ tiền mặt và biên NIM ngân hàng Bắc Âu/Mỹ.",
        "dalio_lens": "Hạ lãi suất kích thích đòn bẩy tín dụng mới, kéo dòng tiền rời khỏi tài sản tiền mặt sang cổ phiếu tăng trưởng dài hạn và hàng hóa thực.",
    },
    {
        "id": "trade_war_tariffs",
        "short": "Thuế quan & Thương chiến",
        "title": "Chiến tranh Thương mại, Thuế quan (IEEPA/232) & Siết Xuất khẩu",
        "badge": "Thương mại & Chuỗi cung ứng",
        "summary": "Áp thuế nhập khẩu 25%-60% và siết kiểm soát công nghệ bán dẫn/AI gây sốc giá vốn, đứt gãy chuỗi cung ứng Á-Âu-Mỹ; đồng thời tạo hàng rào bảo hộ khổng lồ cho sản xuất nội địa Mỹ (thép EAF, năng lượng mặt trời 45X, đất hiếm, antimon chiến lược).",
        "dalio_lens": "Chiến tranh thương mại biến hiệu quả toàn cầu hóa thành chủ quyền chuỗi cung ứng nội địa: biên lợi nhuận dịch chuyển từ nhà nhập khẩu sang nhà sản xuất bảo hộ.",
    },
    {
        "id": "us_elections_policy",
        "short": "Bầu cử & Chính sách Mỹ",
        "title": "Bầu cử Quốc hội Mỹ & Rủi ro Chính sách (ACA, Thuế, Chống Độc quyền)",
        "badge": "Chính sách & Pháp lý Mỹ",
        "summary": "Thay đổi thế cân bằng Quốc hội và chính quyền Mỹ tác động trực diện tới gia hạn trợ cấp ACA, khung thanh toán Medicare Advantage, đàm phán giá thuốc IRA, các vụ kiện chống độc quyền DOJ/FTC, khung pháp lý Stablecoin GENIUS Act và ngân sách quốc phòng/năng lượng.",
        "dalio_lens": "Khi xung đột chính trị phân cực gia tăng, rủi ro pháp lý, thuế doanh nghiệp và điều tiết độc quyền trở thành biến số định giá ngang hàng với chu kỳ kinh tế.",
    },
    {
        "id": "inflation_oil_shock",
        "short": "Lạm phát & Giá Dầu",
        "title": "Lạm phát Neo Cao & Cú sốc Giá Dầu / Hàng hóa ($100+/bbl)",
        "badge": "Lạm phát & Hàng hóa",
        "summary": "Giá dầu thô, khí đốt và cước vận tải vọt lên khiến chi phí nhiên liệu và đầu vào ăn mòn biên lợi nhuận hãng hàng không, ô tô, bán lẻ truyền thống; nhưng giúp các hãng dầu khí thượng nguồn, mỏ vàng/đồng, mạng thanh toán thu phí % danh nghĩa (Visa/Mastercard) và bán lẻ quy mô giữ giá bứt phá.",
        "dalio_lens": "Lạm phát hàng hóa làm suy giảm sức mua tiền pháp định, ưu ái tài sản cứng (năng lượng, kim loại) và doanh nghiệp có quyền chuyển giá tức thời.",
    },
    {
        "id": "geopolitics_nato",
        "short": "Địa chính trị & NATO",
        "title": "Căng thẳng Địa chính trị & Tái vũ trang NATO (2%-3,5% GDP)",
        "badge": "Quốc phòng & An ninh",
        "summary": "Xung đột kéo dài tại Đông Âu/Trung Đông và áp lực tăng ngân sách quốc phòng châu Âu-Mỹ bơm backlog kỷ lục nhiều năm cho nhà thầu vũ khí, radar, tên lửa, khí đốt Na Uy và khoáng sản chiến lược; nhưng đe dọa rủi ro đóng không phận, eo biển Đài Loan và chuỗi sản xuất bán dẫn.",
        "dalio_lens": "Trật tự thế giới chuyển từ hợp tác đa phương sang cạnh tranh chiến lược: chi tiêu quốc phòng trở thành khoản chi bắt buộc phi chu kỳ của các quốc gia.",
    },
    {
        "id": "ai_capex_slowdown",
        "short": "Chững CapEx AI",
        "title": "Đảo chiều Chu kỳ CapEx AI / Hyperscalers Tiêu hóa Công suất",
        "badge": "Phản đề Chu kỳ AI",
        "summary": "Kịch bản đảo ngược kiểu Charlie Munger: nếu các gã khổng lồ đám mây tạm dừng tốc độ đốt CapEx hàng trăm tỷ USD để đợi ROI phần mềm, nhóm GPU/HBM/thiết bị bán dẫn/tuabin điện trung tâm dữ liệu/Neocloud sẽ nén bội số mạnh; trong khi các công ty phần mềm hưởng chi phí suy luận rẻ và nhóm cổ phiếu phòng thủ thu hút dòng tiền quay lại.",
        "dalio_lens": "Mọi chu kỳ đầu tư hạ tầng lớn đều có pha tiêu hóa công suất: người bán xẻng chịu đòn bẩy hoạt động hai chiều khi đơn hàng chậm lại.",
    },
    {
        "id": "credit_recession",
        "short": "Suy thoái & Tín dụng",
        "title": "Suy thoái Kinh tế & Thắt chặt Tín dụng (Credit Crunch / NPL Tăng)",
        "badge": "Suy thoái Vĩ mô",
        "summary": "Khi thất nghiệp tăng và tỷ lệ nợ xấu (NPL/charge-off) leo thang, ngân hàng cho vay dưới chuẩn, fintech BNPL, hàng không, du thuyền, thời trang và các công ty lỗ ròng gánh nợ cao sẽ bị ép bán/nén định giá nặng nề; ngược lại y tế thiết yếu, bán lẻ giá rẻ, vàng và quốc phòng phòng thủ vượt trội.",
        "dalio_lens": "Trong pha suy giảm tín dụng, bảng cân đối ít nợ, tiền mặt ròng dương và nhu cầu thiết yếu là lá chắn sống còn của Morgan Housel và Benjamin Graham.",
    },
    {
        "id": "usd_surge",
        "short": "USD Tăng Mạnh",
        "title": "Đồng USD Tăng Mạnh (DXY Surge / Áp lực Tỷ giá Ngoại tệ)",
        "badge": "Tiền tệ & Tỷ giá FX",
        "summary": "Đồng USD tăng 8%-12% so với EUR/SEK/NOK/GBP/TWD/KRW bào mòn tăng trưởng báo cáo của các tập đoàn đa quốc gia Mỹ thu >45% doanh thu nước ngoài; nhưng lại mở rộng biên lợi nhuận quy đổi cho nhà xuất khẩu Bắc Âu/Châu Âu/Đài Loan/Hàn Quốc bán hàng bằng USD (dầu khí Na Uy, mỏ vàng, bán dẫn TSMC/SK hynix, công nghiệp Thụy Điển).",
        "dalio_lens": "Tỷ giá là van cân bằng giữa các nền kinh tế: đồng nội tệ yếu hỗ trợ nhà xuất khẩu thu USD trong khi siết biên độ quy đổi của đế chế đa quốc gia Mỹ.",
    },
    {
        "id": "crypto_policy",
        "short": "Crypto & Stablecoin",
        "title": "Chính sách Tài sản số, Stablecoin (GENIUS Act) & Chu kỳ Crypto",
        "badge": "Tài sản số & Fintech",
        "summary": "Khung pháp lý minh bạch (GENIUS Act, MiCA) kết hợp thanh khoản thị trường crypto hưng phấn bùng nổ khối lượng giao dịch, lưu hành USDC và lợi nhuận môi giới số; ngược lại mùa đông crypto hay siết quy định sẽ nén mạnh doanh thu phí giao dịch của sàn và thợ đào/hạ tầng blockchain.",
        "dalio_lens": "Tài sản số vận động như tài sản beta thanh khoản cao kết hợp xu hướng thay thế thanh toán xuyên biên giới truyền thống.",
    },
]

# Explicit company-specific overrides: slug -> {scenario_id: (score, reason)}
COMPANY_OVERRIDES = {
    "nvda": {
        "fed_hike": (1, "Tiền mặt ròng khổng lồ và biên gộp ~75% giúp miễn nhiễm lãi vay, dù WACC cao giới hạn mở rộng bội số."),
        "trade_war_tariffs": (-2, "Rủi ro siết kiểm soát xuất khẩu chip AI (Vera Rubin/Blackwell) sang Trung Quốc & Đông Nam Á vẫn là lực cản chính."),
        "geopolitics_nato": (-2, "Phụ thuộc chuỗi đúc chip tiên tiến và đóng gói CoWoS tại TSMC Đài Loan nếu căng thẳng eo biển leo thang."),
        "ai_capex_slowdown": (-3, "Chịu tác động trực diện nhất nếu Hyperscalers ($107,6B Data Center/quý) chậm giải ngân hoặc chuyển sang ASIC nội bộ."),
    },
    "goog": {
        "fed_hike": (1, "Dòng tiền tự do và tiền mặt lớn bảo vệ bảng cân đối, dù chi phí vốn cao ép thị trường soi kỹ ROI CapEx AI."),
        "us_elections_policy": (-2, "Nhạy cảm trực tiếp với phán quyết phân tách hoặc hạn chế độc quyền Search/AdTech của DOJ Mỹ."),
        "ai_capex_slowdown": (-1, "Cloud/TPU tăng trưởng chậm lại, nhưng giảm áp lực khấu hao khổng lồ lên mảng Search cốt lõi."),
        "usd_surge": (-2, "Hơn 50% doanh thu quảng cáo quốc tế chịu lực cản quy đổi tỷ giá khi DXY tăng mạnh."),
    },
    "amzn": {
        "fed_hike": (-1, "Siêu chu kỳ CapEx ~$220B đưa FCF TTM âm -$42,4B và tổng nợ $173,1B khiến chi phí vốn tăng làm giảm dòng tiền ròng."),
        "trade_war_tariffs": (-2, "Thuế quan cao lên hàng nhập khẩu Trung Quốc làm tăng giá vốn bên thứ ba và hạ biên lợi nhuận mảng bán lẻ Bắc Mỹ."),
        "us_elections_policy": (-1, "Áp lực kiện chống độc quyền FTC đối với hệ sinh thái Marketplace/Prime và quy định lao động kho vận."),
        "ai_capex_slowdown": (1, "Nếu toàn ngành hãm CapEx, áp lực đốt tiền hạ tầng giảm nhẹ và AWS giữ biên nhờ khách hàng doanh nghiệp ổn định."),
    },
    "mu": {
        "trade_war_tariffs": (-2, "Rủi ro trả đũa thương mại Trung Quốc và thuế quan thiết bị cho chuỗi cung ứng bộ nhớ toàn cầu."),
        "geopolitics_nato": (-1, "Căng thẳng Á Đông tác động tới chuỗi lắp ráp/kiểm thử châu Á dù nhà máy Hiroshima và Idaho đang mở rộng."),
        "ai_capex_slowdown": (-3, "Biên EBIT kỷ lục 74% phụ thuộc hoàn toàn vào chu kỳ HBM4/DRAM AI; nếu CapEx hạ nhiệt sẽ đảo chiều giá bộ nhớ rất nhanh."),
    },
    "oscr": {
        "fed_hike": (2, "Danh mục float bảo hiểm thu nhập cao hơn từ trái phiếu ngắn hạn giúp bổ trợ dòng tiền trong giai đoạn tái cơ cấu."),
        "trade_war_tariffs": (1, "Hoạt động thuần nội địa Mỹ, không chịu thuế quan hàng hóa nhập khẩu."),
        "us_elections_policy": (-3, "Rủi ro sinh tử phụ thuộc quyết định của Quốc hội Mỹ về gia hạn hoặc thay đổi trợ cấp phí bảo hiểm ACA 2027."),
        "credit_recession": (1, "Nhu cầu bảo hiểm y tế ACA có tính phòng thủ tương đối và tỷ lệ thất nghiệp tăng có thể đẩy thêm người vào sàn ACA."),
    },
    "unh": {
        "fed_hike": (1, "Thu nhập đầu tư trên danh mục float khổng lồ hưởng lợi từ lãi suất ngắn hạn cao."),
        "us_elections_policy": (-2, "Nhạy cảm trực tiếp với chính sách Medicare Advantage (CMS V28), siết PBM Optum Rx và điều tra DOJ."),
        "ai_capex_slowdown": (2, "Cổ phiếu phòng thủ chất lượng cao hút dòng tiền tổ chức luân chuyển khỏi nhóm bán dẫn khi chu kỳ AI hạ nhiệt."),
        "credit_recession": (2, "Dịch vụ y tế và bảo hiểm thiết yếu ít co giãn theo chu kỳ suy thoái kinh tế."),
    },
    "jpm": {
        "fed_hike": (2, "Lợi thế $655B CASA chi phí thấp mở rộng thu nhập lãi ròng (NII) khi đường cong lãi suất neo cao mà tín dụng chưa vỡ."),
        "fed_cut": (-1, "Hạ lãi suất bào mòn NIM dần dù hỗ trợ hoạt động ngân hàng đầu tư (IB) và phát hành vốn cổ phần."),
        "us_elections_policy": (2, "Nới lỏng khung vốn Basel III Endgame và hoạt động M&A dưới Quốc hội thân thiện giúp CIB bứt phá."),
        "credit_recession": (-1, "Phải trích lập dự phòng nợ xấu thẻ tín dụng/CRE tăng, dù pháo đài vốn 2,89x P/TBV giúp gom thị phần."),
    },
    "saab": {
        "geopolitics_nato": (3, "Hưởng lợi trực tiếp hàng đầu từ tái vũ trang Bắc Âu/NATO với backlog kỷ lục 364,2 tỷ SEK."),
        "usd_surge": (2, "Doanh thu quốc phòng xuất khẩu hưởng lợi quy đổi khi USD mạnh lên so với SEK (cần theo dõi hedge accounting)."),
        "credit_recession": (2, "Ngân sách quốc phòng được chính phủ bảo chứng, miễn nhiễm chu kỳ suy thoái tiêu dùng."),
    },
    "abb": {
        "fed_cut": (2, "Hạ lãi suất thúc đẩy CapEx lưới điện, tự động hóa nhà máy và xây dựng công nghiệp toàn cầu."),
        "ai_capex_slowdown": (-2, "Electrification (25,6% EBITA) hưởng lợi cực lớn từ đơn hàng Data Center AI +70%, nên sẽ chậm lại nếu AI tạm nghỉ."),
        "usd_surge": (1, "Cấu trúc toàn cầu cân bằng USD/EUR/CHF giúp giảm sốc tỷ giá dù quy đổi sang CHF."),
    },
    "sand": {
        "inflation_oil_shock": (2, "Giá vàng và đồng cao thúc đẩy khách hàng mỏ đẩy mạnh hậu mãi SMRS (chiếm 51,8% doanh thu)."),
        "usd_surge": (2, "Bán thiết bị mỏ định giá USD trong khi cấu trúc chi phí gốc Bắc Âu giúp biên lợi nhuận mở rộng khi DXY tăng."),
        "credit_recession": (-1, "Mảng cắt gọt kim loại công nghiệp SMS nhạy cảm với PMI sản xuất toàn cầu suy giảm."),
    },
    "lug": {
        "fed_cut": (2, "Lãi suất thực giảm là chất xúc tác cổ điển đẩy giá vàng cao hơn, nhân đôi FCF không nợ vay của Fruta del Norte."),
        "inflation_oil_shock": (3, "Vàng là hầm trú ẩn lạm phát hàng đầu; biên gộp ~67% khuếch đại dòng tiền cổ tức 100% FCF."),
        "usd_surge": (2, "Doanh thu USD từ mỏ vàng kết hợp cổ phiếu niêm yết SEK giúp nhà đầu tư Thụy Điển hưởng lợi tỷ giá kép."),
        "credit_recession": (2, "Nhu cầu trú ẩn vàng thường vượt trội thị trường chung trong suy thoái."),
    },
    "lumi": {
        "fed_cut": (2, "Lãi suất giảm kích thích giá đồng toàn cầu và hạ chi phí phát triển siêu khu mỏ Vicuña với BHP."),
        "inflation_oil_shock": (2, "Đồng là kim loại hưởng lợi trực tiếp từ chu kỳ hàng hóa và điện khí hóa."),
        "credit_recession": (-2, "Giá đồng cực nhạy với sản lượng công nghiệp Trung Quốc và suy thoái toàn cầu."),
    },
    "mtrs": {
        "ai_capex_slowdown": (-2, "Hạ tầng làm mát trung tâm dữ liệu AI (Data Center Technologies) là động lực tăng trưởng định giá chính."),
        "fed_hike": (-1, "Đòn bẩy nợ ~3,4x EBITDA khiến lãi vay ăn mòn dòng tiền khi lãi suất neo cao."),
        "fed_cut": (2, "Giảm gánh nặng lãi vay trên đòn bẩy 3,4x và kích hoạt đầu tư pin/phòng sạch."),
    },
    "crcl": {
        "fed_hike": (3, "Mô hình hưởng lợi lãi suất Kho bạc trên ~$74B dự trữ USDC: mỗi +50 bps lãi suất bổ sung hàng trăm triệu USD lãi thuần."),
        "fed_cut": (-3, "Rủi ro chí tử với biên EBIT lõi (chỉ 5%-7% khi trừ ARC): hạ lãi suất bào mòn trực tiếp Reserve Income."),
        "us_elections_policy": (2, "Đạo luật GENIUS Act và khung cấp phép liên bang là lá chắn giúp USDC giành thị phần từ USDT tại Mỹ."),
        "crypto_policy": (3, "Cực nhạy với khối lượng phát hành USDC và thanh khoản on-chain trong chu kỳ tiền mã hóa."),
    },
    "coin": {
        "fed_hike": (1, "Hưởng lợi phần chia 30% doanh thu lãi dự trữ USDC với Circle, nhưng làm giảm khẩu vị rủi ro giao dịch crypto."),
        "us_elections_policy": (3, "Chính quyền & Quốc hội thân thiện tài sản số mở đường cho sản phẩm phái sinh/staking và chấm dứt kiện SEC."),
        "crypto_policy": (3, "Hệ số beta cao nhất theo khối lượng giao dịch crypto, giá Bitcoin và mở rộng USDC."),
    },
    "hood": {
        "fed_cut": (1, "Kích hoạt dòng tiền đầu tư cá nhân vào cổ phiếu/options/crypto, dù phần thu NII từ tiền ký quỹ giảm nhẹ."),
        "us_elections_policy": (2, "Prediction Markets (+6x YoY) và mảng crypto hưởng lợi mạnh từ khung pháp lý cởi mở."),
        "crypto_policy": (2, "Doanh thu crypto, staking và thanh khoản bán lẻ gắn chặt với tâm lý thị trường tài sản số."),
    },
    "klar": {
        "fed_hike": (-3, "Chi phí vốn huy động cho Fair Financing tăng mạnh trong khi rủi ro nợ xấu tiêu dùng leo thang."),
        "fed_cut": (3, "Giảm mạnh chi phí tài trợ danh mục BNPL và cải thiện tỷ lệ trả nợ đúng hạn của người tiêu dùng."),
        "credit_recession": (-3, "Mô hình tín dụng tiêu dùng ngắn hạn/BNPL cực nhạy với thất nghiệp và tổn thất tín dụng tăng."),
    },
    "sofi": {
        "fed_hike": (-1, "Lãi suất cao làm chậm tái cấp vốn vay sinh viên/thế chấp dù NII trên tiền gửi $51B giữ tốt."),
        "fed_cut": (2, "Mở khóa làn sóng tái cấp vốn vay sinh viên & thế chấp vốn là động cơ lợi nhuận truyền thống của SoFi."),
        "credit_recession": (-2, "Danh mục vay tín chấp cá nhân chịu áp lực tăng tỷ lệ xóa nợ (NCO) khi kinh tế suy thoái."),
    },
    "spcx": {
        "geopolitics_nato": (3, "Starshield & hợp đồng phóng quân sự Space Force Mỹ tăng mạnh theo chi tiêu quốc phòng không gian."),
        "us_elections_policy": (2, "Hợp đồng NASA Artemis, cấp phép phóng FAA và phổ tần Starlink nhạy cảm trực diện với chính quyền Mỹ."),
        "ai_capex_slowdown": (-2, "Mảng Super Intelligence mới nổi ($7,56B Q3) phụ thuộc mạnh vào nhu cầu tính toán AI quy mô lớn."),
    },
    "ant": {
        "fed_hike": (-2, "Dòng tiền âm do cam kết compute khổng lồ khiến WACC cao gây áp lực định giá kỳ hạn rất dài."),
        "fed_cut": (2, "Hạ chi phí vốn cho tăng trưởng ARR siêu tốc và thúc đẩy ngân sách AI doanh nghiệp."),
        "us_elections_policy": (-1, "Rủi ro quy định kiểm soát an toàn AI liên bang và tranh chấp bản quyền/chính sách mua sắm công."),
        "ai_capex_slowdown": (-2, "Nếu doanh nghiệp thắt chặt ngân sách thử nghiệm AI, tốc độ tăng NRR có thể chậm lại dù API suy luận rẻ đi."),
    },
    "fslr": {
        "trade_war_tariffs": (3, "Người thắng lớn nhất của thuế quan Mỹ: thuế AD/CVD >100% lên pin Ấn Độ/ĐNÁ bảo vệ giá bán nội địa $0,36/W."),
        "us_elections_policy": (-2, "Rủi ro Quốc hội Mỹ thu hẹp hoặc rút ngắn ưu đãi thuế sản xuất Section 45X IRA ($2B+/năm)."),
        "fed_cut": (2, "Hạ lãi suất giúp chi phí tài trợ các dự án điện mặt trời quy mô lớn (utility-scale) hấp dẫn trở lại."),
    },
    "nue": {
        "trade_war_tariffs": (3, "Thuế thép Section 232 & chống bán phá giá giữ giá thép cuộn Mỹ cao vượt trội, bảo vệ biên EAF >20%."),
        "fed_cut": (2, "Hạ lãi suất kích thích xây dựng phi dân dụng, nhà ở và công nghiệp hạ tầng Mỹ."),
        "credit_recession": (-2, "Sản lượng và spread thép luôn co hẹp nhanh trong pha suy thoái công nghiệp."),
    },
    "mp": {
        "trade_war_tariffs": (3, "Căng thẳng đất hiếm Mỹ-Trung biến Mountain Pass & nam châm Texas thành tài sản chiến lược được DoD bảo chứng sàn $110/kg."),
        "geopolitics_nato": (3, "Chuỗi cung ứng quốc phòng phương Tây bắt buộc mua đất hiếm ngoài Trung Quốc cho tên lửa/F-35/drone."),
    },
    "uamy": {
        "trade_war_tariffs": (3, "Lệnh cấm/hạn chế xuất khẩu antimon của Trung Quốc đẩy giá vọt và kích hoạt hợp đồng độc quyền DLA $245M."),
        "geopolitics_nato": (3, "Antimon là nguyên liệu không thể thay thế trong đạn dược và pin quân sự NATO."),
    },
    "tsm": {
        "trade_war_tariffs": (-2, "Áp lực thuế quan bán dẫn Mỹ và chi phí xây Fab Arizona làm pha loãng biên gộp 3%-4%."),
        "geopolitics_nato": (-3, "Rủi ro địa chính trị eo biển Đài Loan là yếu tố chiết khấu lớn nhất lên toàn bộ công suất N2/N3/CoWoS."),
        "ai_capex_slowdown": (-3, "HPC chiếm 68% doanh thu: chậm CapEx AI tác động trực tiếp đến công suất N2/N3 và nâng giá CoWoS."),
        "usd_surge": (2, "Doanh thu định giá bằng USD (79% Bắc Mỹ) trong khi phần lớn chi phí vận hành bằng TWD."),
    },
    "aapl": {
        "trade_war_tariffs": (-3, "Phơi nhiễm nặng nề trước thuế quan Mỹ-Trung vì chuỗi lắp ráp iPhone tại Trung Quốc/Ấn Độ và 17% doanh thu Greater China."),
        "us_elections_policy": (-2, "Chịu sức ép chống độc quyền DOJ với hệ sinh thái iOS/App Store và phí Google mặc định."),
        "usd_surge": (-2, "Gần 60% doanh thu ngoài nước Mỹ chịu tác động quy đổi tỷ giá khi đồng USD tăng mạnh."),
    },
    "skhy": {
        "trade_war_tariffs": (-2, "Siết xuất khẩu HBM và thiết bị sang nhà máy Wuxi (Trung Quốc) tạo bất ổn chuỗi cung ứng."),
        "geopolitics_nato": (-2, "Nhạy cảm với căng thẳng địa chính trị Đông Á và chuỗi đóng gói AI."),
        "ai_capex_slowdown": (-3, "Doanh thu HBM3E/HBM4 chiếm phần lớn biên EBIT kỷ lục ~80%; rủi ro đảo chiều chu kỳ cực lớn nếu CapEx chững lại."),
        "usd_surge": (2, "Xuất khẩu bộ nhớ tính bằng USD trong khi chi phí sản xuất lõi tại Hàn Quốc bằng KRW."),
    },
    "avgo": {
        "trade_war_tariffs": (-2, "70,8% doanh thu xuất hóa đơn qua khu vực APAC/chuỗi đóng gói khiến doanh nghiệp nhạy cảm với siết xuất khẩu AI."),
        "ai_capex_slowdown": (-3, "Định giá hiện tại đặt cược vào doanh thu AI XPU/Networking ($58B FY26 -> $115B FY27)."),
    },
    "intc": {
        "trade_war_tariffs": (1, "Áp lực tự chủ đúc chip Mỹ giúp Intel Foundry 18A có thêm lý do chiến lược với các khách hàng Mỹ."),
        "us_elections_policy": (-1, "Phụ thuộc vào cấu trúc giải ngân CHIPS Act và cổ phần không biểu quyết 9,9% của Chính phủ Mỹ."),
    },
    "tsla": {
        "fed_cut": (2, "Hạ lãi suất vay mua ô tô là đòn bẩy tức thì cải thiện sức mua EV toàn cầu và giảm chiết khấu tài chính."),
        "trade_war_tariffs": (-2, "Rủi ro trả đũa thuế quan tại Trung Quốc (~20% doanh thu & Giga Shanghai) và Châu Âu."),
        "us_elections_policy": (-1, "Cắt bỏ tín dụng thuế EV $7.500 và quy định ZEV ảnh hưởng nhu cầu Mỹ, dù khung cấp phép FSD/Robotaxi có thể nới lỏng."),
        "inflation_oil_shock": (1, "Giá xăng dầu tăng cao thúc đẩy động lực chuyển đổi sang xe điện và lưu trữ Megapack."),
    },
    "gev": {
        "us_elections_policy": (-1, "Mảng Wind chịu rủi ro cắt ưu đãi điện gió, dù Power khí đốt & Grid vẫn chạy hết công suất cho Data Center."),
        "ai_capex_slowdown": (-2, "Đặt chỗ tuabin khí 122 GW và Grid $42B backlog tăng bùng nổ nhờ nút thắt điện trung tâm dữ liệu AI."),
    },
    "enr1n": {
        "ai_capex_slowdown": (-2, "Grid Technologies & Gas Services hưởng lợi mạnh từ nhu cầu điện trung tâm dữ liệu toàn cầu."),
        "usd_surge": (1, "Mảng Americas chiếm 34,8% doanh thu quy đổi thuận lợi về EUR khi USD mạnh."),
    },
    "lmt": {
        "geopolitics_nato": (3, "Nhà thầu F-35 và tên lửa PAC-3/HIMARS/THAAD hưởng lợi trực tiếp với backlog kỷ lục $292B."),
        "us_elections_policy": (1, "Ngân sách quốc phòng Mỹ 2027 là biến số quyết định tốc độ giải ngân và biên hợp đồng."),
        "credit_recession": (2, "71,6% doanh thu từ Chính phủ Mỹ & đồng minh bảo vệ dòng tiền bất chấp suy thoái."),
    },
    "rhmg": {
        "geopolitics_nato": (3, "Tâm điểm tái vũ trang Châu Âu với mục tiêu 2%-3,5% GDP NATO (đạn pháo 155mm, xe tăng, phòng không, backlog €78B)."),
        "credit_recession": (2, "Hợp đồng quốc phòng dài hạn do các bộ quốc phòng châu Âu bảo lãnh gần như miễn nhiễm chu kỳ kinh tế."),
    },
    "ryaay": {
        "inflation_oil_shock": (-1, "Giá dầu $130/bbl làm tăng chi phí nhiên liệu sau 2027, nhưng phòng hộ 80% ở ~$67/bbl giúp Ryanair đè bẹp đối thủ ngắn hạn."),
        "credit_recession": (-1, "Suy thoái kéo giảm vé phụ trợ (ancillary), nhưng cấu trúc giá rẻ nhất Châu Âu giúp hút khách từ hãng truyền thống."),
    },
    "aal": {
        "fed_hike": (-3, "Tổng nợ ~$37,2B khiến lãi suất cao tiếp tục bóp nghẹt FCF và làm chậm mục tiêu giảm nợ."),
        "inflation_oil_shock": (-3, "Ít phòng hộ nhiên liệu; giá dầu bay vọt lên $4,70/gal kéo AAL lỗ ngay trong Q4."),
        "credit_recession": (-3, "Đòn bẩy nợ cao và nhu cầu bay nội địa/công tác suy giảm sẽ tác động nặng nề."),
    },
    "dal": {
        "inflation_oil_shock": (-2, "Cú sốc dầu đã làm lãi ròng Q3 giảm -47% YoY dù sở hữu nhà máy lọc dầu Trainer hỗ trợ một phần."),
        "credit_recession": (-2, "Chi tiêu thẻ Amex và vé hạng thương gia có thể chậm lại nếu doanh nghiệp cắt ngân sách công tác."),
    },
    "lly": {
        "us_elections_policy": (-2, "Rủi ro áp trần giá thuốc GLP-1/Mounjaro/Zepbound qua cơ chế đàm phán IRA Medicare."),
        "ai_capex_slowdown": (2, "Cổ phiếu tăng trưởng y tế hiếm hoi thu hút dòng tiền khi chu kỳ phần cứng AI chững lại."),
        "credit_recession": (2, "Nhu cầu thuốc tiểu đường và béo phì có tính phòng thủ cao qua chu kỳ kinh tế."),
    },
    "nvo": {
        "us_elections_policy": (-2, "Chịu áp lực giảm giá Ozempic/Wegovy tại Mỹ qua kênh Medicare và cạnh tranh thuốc pha chế (compounding)."),
        "usd_surge": (2, "Hơn 55% doanh thu từ thị trường Mỹ bằng USD trong khi BCTC hạch toán bằng DKK."),
    },
    "hum": {
        "us_elections_policy": (-3, "Phơi nhiễm cao nhất với tỷ lệ thanh toán Medicare Advantage (CMS V28) và xếp hạng Star Ratings."),
        "fed_hike": (1, "Thu nhập đầu tư trên $25B danh mục float bảo hiểm hỗ trợ bù đắp biên MLR mỏng."),
    },
    "cnc": {
        "us_elections_policy": (-3, "Phụ thuộc nặng nề vào chính sách gia hạn trợ cấp ACA Marketplace (3,4M hội viên) và ngân sách Medicaid."),
    },
    "elv": {
        "us_elections_policy": (-2, "Biên Medicaid đang ở đáy chu kỳ và phụ thuộc tái định giá gói bảo hiểm tại các bang Mỹ."),
    },
    "cvs": {
        "us_elections_policy": (-2, "Caremark PBM đối mặt siết minh bạch spread pricing của Quốc hội/FTC cùng áp lực Medicare Advantage tại Aetna."),
    },
    "ci": {
        "us_elections_policy": (-2, "Evernorth / Express Scripts chịu giám sát gắt gao từ FTC dù đã bán mảng Medicare Advantage giúp giảm rủi ro CMS."),
    },
    "cost": {
        "trade_war_tariffs": (1, "Nhờ sức mua tập trung và Kirkland Signature, Costco hấp thụ thuế quan tốt hơn đối thủ để giành thêm thị phần."),
        "inflation_oil_shock": (2, "Lạm phát đẩy người tiêu dùng tìm đến kho sỉ giá trị và tỷ lệ gia hạn thẻ 92,9% giữ vững lợi nhuận."),
        "credit_recession": (2, "Khách hàng thu nhập trung-khá duy trì mua sắm thiết yếu số lượng lớn trong suy thoái."),
    },
    "wmt": {
        "trade_war_tariffs": (1, "Quy mô số 1 tại Mỹ giúp đàm phán nhà cung cấp tốt nhất và chuyển chi phí sang mảng quảng cáo/hội viên."),
        "inflation_oil_shock": (2, "Tạp hóa chiếm >55% doanh thu biến Walmart thành điểm đến hút khách tiết kiệm khi giá thực phẩm tăng."),
        "credit_recession": (2, "Hưởng lợi hiệu ứng 'trade-down' từ nhóm khách hàng trung và thượng lưu trong suy thoái."),
    },
    "hd": {
        "fed_hike": (-2, "Lãi suất thế chấp >6,5%-7% đóng băng giao dịch nhà ở Mỹ và trì hoãn dự án cải tạo lớn."),
        "fed_cut": (3, "Hạ lãi suất mở khóa chu kỳ mua nhà và sửa chữa nhà cửa (Big-Ticket + Pro backlog) bị dồn nén nhiều năm."),
    },
    "xom": {
        "inflation_oil_shock": (3, "Lợi nhuận thượng nguồn Permian & Guyana bùng nổ trực tiếp theo giá dầu/khí và biên lọc dầu."),
        "geopolitics_nato": (2, "Rủi ro gián đoạn nguồn cung Trung Đông đẩy phí bảo hiểm địa chính trị vào giá dầu Brent/WTI."),
        "credit_recession": (-2, "Cầu dầu mỏ toàn cầu và biên hóa dầu suy giảm nếu suy thoái công nghiệp kéo dài."),
    },
    "cvx": {
        "inflation_oil_shock": (3, "4M boe/d sản lượng Permian/TCO/Guyana chuyển hóa giá dầu cao thẳng thành FCF và buyback."),
        "geopolitics_nato": (2, "Hưởng lợi phần bù địa chính trị năng lượng dù cần theo dõi rủi ro tại Kazakhstan/Venezuela."),
    },
    "eqnr": {
        "inflation_oil_shock": (3, "85,6% lợi nhuận từ E&P Norway cực nhạy với giá khí đốt Châu Âu và dầu thô Biển Bắc."),
        "geopolitics_nato": (3, "Nhà cung cấp khí đốt đường ống số 1 thay thế khí Nga cho Châu Âu khi căng thẳng Đông Âu kéo dài."),
        "usd_surge": (1, "Xuất khẩu dầu khí thu USD trong khi một phần chi phí dịch vụ NCS bằng NOK."),
    },
    "nem": {
        "fed_cut": (2, "Chi phí cơ hội nắm giữ vàng giảm giúp giá vàng bứt phá, tăng mạnh biên trên AISC ~$1.520/oz."),
        "inflation_oil_shock": (2, "Dù giá dầu tăng làm nhích chi phí khai thác, giá vàng trú ẩn lạm phát tăng vượt trội."),
        "credit_recession": (2, "Đệm tiền mặt ròng +$3,24B và tính trú ẩn của vàng giúp vượt trội thị trường suy thoái."),
    },
    "fcx": {
        "fed_cut": (2, "Nới lỏng tín dụng toàn cầu và nhu cầu lưới điện/EV hỗ trợ giá đồng ($6+/lb)."),
        "trade_war_tariffs": (1, "Thị phần 35% khai thác nội địa Mỹ hưởng lợi nếu Mỹ áp thuế đồng nhập khẩu, nhưng rủi ro kinh tế Trung Quốc chậm lại."),
        "credit_recession": (-2, "Giá đồng ('Dr. Copper') giảm mạnh khi sản xuất công nghiệp và bất động sản toàn cầu suy thoái."),
    },
    "lulu": {
        "trade_war_tariffs": (-2, "Phụ thuộc chuỗi dệt may Châu Á và đang gặp áp lực doanh số tại Bắc Mỹ lẫn Trung Quốc."),
        "credit_recession": (-2, "Quần áo thể thao cao cấp không thiết yếu dễ bị cắt giảm chi tiêu hoặc buộc khuyến mãi."),
    },
    "anf": {
        "trade_war_tariffs": (-2, "Nhạy cảm với thuế nhập khẩu hàng may mặc dù từng nhận hoàn thuế IEEPA năm 2026."),
        "credit_recession": (-2, "Thời trang bán lẻ nhạy chu kỳ tiêu dùng trẻ và nguy cơ khuyến mãi toàn ngành."),
    },
    "rcl": {
        "fed_cut": (2, "Giảm chi phí tái cấp vốn khối nợ đóng tàu mới và kích thích chi tiêu giải trí hộ gia đình."),
        "inflation_oil_shock": (-2, "Chi phí nhiên liệu hàng hải và áp lực lạm phát vé du lịch ăn mòn biên Net Yield."),
        "credit_recession": (-2, "Du thuyền cao cấp là khoản chi không thiết yếu dễ bị hoãn nếu kinh tế suy thoái."),
    },
    "b": {
        "fed_cut": (2, "Lãi suất thực thấp hỗ trợ giá vàng >$4.000/oz và giảm chi phí vốn cho dự án đồng Lumwana."),
        "inflation_oil_shock": (2, "Vàng đóng vai trò phòng vệ lạm phát truyền thống."),
        "geopolitics_nato": (2, "Căng thẳng địa chính trị hỗ trợ vàng dù Barrick cần quản trị rủi ro hoạt động tại Mali/Zambia."),
    },
}


def load_all_stocks():
    ci = json.loads(CHAT_INDEX_PATH.read_text(encoding="utf-8"))
    stocks = ci["stocks"]
    orig12 = json.loads(ORIG12_PATH.read_text(encoding="utf-8")) if ORIG12_PATH.exists() else {}
    raw_map = {}
    for rp in RAW_DIR.glob("*.json"):
        raw_map[rp.stem] = json.loads(rp.read_text(encoding="utf-8"))
    res_map = {}
    for rp in RES_DIR.glob("*.json"):
        res_map[rp.stem] = json.loads(rp.read_text(encoding="utf-8"))
    return stocks, orig12, raw_map, res_map


def clamp_score(v):
    return max(-3, min(3, int(round(v))))


def default_score_and_reason(st, sc_id, raw, res, orig_m):
    slug = st["slug"]
    cat = st.get("category") or ""
    sub = (st.get("sub_sector") or "").lower()
    cur = st.get("currency") or "USD"
    lynch = (st.get("lynch_type") or "").lower()
    pe_f = st.get("pe_fwd") or (orig_m.get("target_pe") if orig_m else None)
    ebit_m = st.get("ebit_margin")
    if ebit_m is None and orig_m and orig_m.get("ebit_margin_pct") is not None:
        ebit_m = orig_m["ebit_margin_pct"] / 100.0
    rev_g = st.get("rev_growth")
    cash = st.get("cash") or 0.0
    debt = st.get("debt") or 0.0
    net_cash_pos = cash > debt * 1.1
    high_debt = debt > cash * 2.5 and debt > 1e9
    loss_making = (ebit_m is not None and ebit_m < 0.03)
    is_us = cur == "USD" and not slug in ("tsm", "skhy", "ryaay", "eqnr", "b", "cnq", "grab", "nvo", "azn")
    is_eu = cur in ("EUR", "SEK", "NOK", "DKK", "GBp", "GBP", "CHF")
    is_gold = slug in ("nem", "b", "lug", "msa")
    is_copper_steel = slug in ("fcx", "lumi", "bol", "nue", "ssabb", "mp", "uamy")
    is_insurer = slug in ("oscr", "unh", "elv", "ci", "hum", "cnc", "cvs")
    is_pharma = (cat == "Y tế & Dược phẩm") and not is_insurer
    is_bank = (cat == "Tài chính & Ngân hàng") and slug not in ("v", "ma", "crcl", "coin", "hood", "sofi", "etor", "klar", "avanz")
    is_fintech_rate = slug in ("crcl", "coin", "hood", "etor", "avanz")
    is_fintech_credit = slug in ("klar", "sofi", "axp")

    # 1. fed_hike
    if sc_id == "fed_hike":
        if is_bank:
            return 2, f"Ngân hàng hưởng lợi từ đường cong lãi suất neo cao giúp duy trì NIM và lợi suất tiền gửi CASA."
        if is_fintech_rate:
            return 1, f"Thu nhập lãi từ tiền mặt khách hàng/dự trữ tăng lên, dù khối lượng giao dịch mạo hiểm có thể hạ nhiệt."
        if is_insurer:
            return 1, f"Danh mục đầu tư float bảo hiểm hưởng lợi lợi suất trái phiếu ngắn hạn cao hơn."
        if is_fintech_credit:
            return -2, f"Chi phí vốn huy động tăng và áp lực nợ xấu người tiêu dùng bào mòn biên lợi nhuận."
        if cat == "Hàng không" or high_debt:
            return -2, f"Chi phí lãi vay tăng trên đòn bẩy nợ lớn và áp lực chiết khấu dòng tiền tương lai."
        if loss_making or (pe_f and pe_f > 32) or cat in ("Phần mềm & Nền tảng", "Công nghệ & AI"):
            if net_cash_pos and (ebit_m or 0) > 0.25:
                return 0, f"Đệm tiền mặt ròng và biên lợi nhuận cao cân bằng áp lực chiết khấu WACC khi lãi suất neo cao."
            return -2, f"WACC tăng nén mạnh bội số định giá cổ phiếu tăng trưởng/kỳ hạn dài hoặc chưa tạo FCF dồi dào."
        if net_cash_pos:
            return 1, f"Bảng cân đối tiền mặt ròng dương giúp thu lãi tiền gửi thay vì chịu gánh nặng chi phí vay."
        return 0, f"Tác động trung tính: chi phí vốn tăng nhẹ được cân bằng bởi sức mạnh dòng tiền lõi."

    # 2. fed_cut
    if sc_id == "fed_cut":
        if is_bank:
            return -1, f"Lãi suất điều hành giảm gây áp lực thu hẹp dần biên lãi ròng (NIM), bù đắp một phần nhờ nhu cầu tín dụng."
        if is_fintech_rate:
            return -1, f"Giảm thu nhập lãi tiền mặt ký quỹ, dù thanh khoản thị trường chứng khoán/crypto thường sôi động hơn."
        if is_fintech_credit or slug in ("hd", "tsla", "gm", "f"):
            return 2, f"Giảm chi phí vốn vay tiêu dùng, thẻ, mua nhà/ô tô và hỗ trợ chất lượng tín dụng."
        if is_gold:
            return 2, f"Lãi suất thực giảm làm giảm chi phí cơ hội nắm giữ vàng, thường đẩy giá vàng bứt phá."
        if cat in ("Công nghệ & AI", "Phần mềm & Nền tảng", "Bán dẫn & Phần cứng") or high_debt:
            return 2, f"Hạ lãi suất chiết khấu WACC giúp nới rộng bội số P/E mục tiêu và giảm áp lực chi phí nợ."
        if cat == "Hàng không" or cat == "Tiêu dùng & Bán lẻ":
            return 1, f"Kích thích chi tiêu tiêu dùng, du lịch và hạ chi phí tái cấp vốn đội bay/cửa hàng."
        return 1, f"Mặt bằng chi phí vốn nới lỏng hỗ trợ mở rộng định giá tương đối của tài sản cổ phiếu."

    # 3. trade_war_tariffs
    if sc_id == "trade_war_tariffs":
        if slug in ("fslr", "nue", "mp", "uamy"):
            return 3, f"Hưởng lợi trực diện hàng rào thuế quan bảo hộ sản xuất nội địa Mỹ và chuỗi cung ứng đồng minh."
        if cat == "Bán dẫn & Phần cứng":
            return -2, f"Phơi nhiễm nặng với kiểm soát xuất khẩu sang Trung Quốc và thuế quan lên chuỗi cung ứng bán dẫn Á-Mỹ."
        if cat in ("Công nghiệp & Ô tô",) and slug in ("gm", "f", "volvb", "ba", "air", "tsla"):
            return -2, f"Thuế nhập khẩu linh kiện/xe và nguy cơ trả đũa thương mại làm tăng giá vốn và gián đoạn chuỗi cung ứng."
        if cat == "Tiêu dùng & Bán lẻ" and slug in ("lulu", "anf", "clasb", "aapl"):
            return -2, f"Chuỗi gia công châu Á chịu trực tiếp thuế nhập khẩu IEEPA/301 làm ép biên gộp nếu khó tăng giá bán."
        if cat == "Quốc phòng & An ninh":
            return 1, f"Căng thẳng chiến lược thúc đẩy nội địa hóa chuỗi cung ứng quốc phòng, ít phụ thuộc thị trường Trung Quốc."
        if is_insurer or is_bank:
            return 1, f"Hoạt động dịch vụ tài chính/y tế nội địa gần như miễn nhiễm trực tiếp trước thuế quan hàng hóa."
        return 0, f"Tác động gián tiếp không đáng kể so với nhóm sản xuất xuất nhập khẩu xuyên biên giới."

    # 4. us_elections_policy
    if sc_id == "us_elections_policy":
        if is_insurer:
            return -2, f"Nhạy cảm trực diện với quyết định của Quốc hội Mỹ về trợ cấp ACA, định mức Medicare Advantage và quy định PBM."
        if is_pharma:
            return -2, f"Chịu rủi ro đàm phán giá thuốc Medicare (IRA) và sức ép giảm chi phí y tế công từ Quốc hội Mỹ."
        if slug in ("v", "ma", "axp", "goog", "meta", "amzn", "aapl", "bkng"):
            return -1, f"Chịu giám sát chống độc quyền DOJ/FTC hoặc dự luật phí quẹt thẻ (Credit Card Competition Act)."
        if slug in ("xom", "cvx", "cop", "lmt", "rtx", "gd", "pltr", "crcl", "coin", "hood"):
            return 2, f"Hưởng lợi nếu chính sách Mỹ ưu tiên cấp phép dầu khí, ngân sách quốc phòng và khung pháp lý crypto/stablecoin."
        if is_eu and cat in ("Quốc phòng & An ninh",):
            return 2, f"Áp lực chia sẻ gánh nặng NATO từ Mỹ buộc Châu Âu đẩy nhanh tự chủ và tăng chi ngân sách quốc phòng."
        return 0, f"Phơi nhiễm chính sách Quốc hội Mỹ ở mức vừa phải, phụ thuộc chủ yếu vào thuế TNDN chung."

    # 5. inflation_oil_shock
    if sc_id == "inflation_oil_shock":
        if cat == "Năng lượng & Dầu khí":
            return 3, f"Hưởng lợi trực tiếp và mạnh nhất: giá dầu/khí leo thang khuếch đại FCF thượng nguồn và cổ tức/buyback."
        if is_gold or slug in ("fcx", "lumi", "bol", "nue", "ssabb", "cat", "de"):
            return 2, f"Tài sản cứng và hàng hóa công nghiệp tăng giá giúp bù đắp chi phí năng lượng, giữ biên gộp tốt."
        if slug in ("v", "ma", "axp"):
            return 2, f"Mô hình thu % trên giá trị thanh toán danh nghĩa hưởng lợi tự nhiên khi mặt bằng giá hàng hóa/nhiên liệu tăng."
        if slug in ("cost", "wmt", "axfo", "ko", "pep", "apotea"):
            return 1, f"Sức mạnh quy mô và danh mục hàng thiết yếu cho phép chuyển chi phí đầu vào và thu hút khách tiết kiệm."
        if cat == "Hàng không":
            return -3, f"Nhiên liệu hàng không là cấu phần chi phí lớn nhất; cú sốc giá dầu $100+ nhanh chóng thổi bay lợi nhuận."
        if cat in ("Tiêu dùng & Bán lẻ", "Công nghiệp & Ô tô"):
            return -1, f"Lạm phát bào mòn sức mua hộ gia đình và đẩy chi phí logistics, nguyên liệu đầu vào tăng cao."
        return 0, f"Chi phí tiền lương/vận hành nhích tăng nhưng không bị sốc nhiên liệu trực diện."

    # 6. geopolitics_nato
    if sc_id == "geopolitics_nato":
        if cat == "Quốc phòng & An ninh":
            return 3, f"Hưởng lợi cấu trúc nhiều năm từ chu kỳ tái vũ trang NATO (2%-3,5% GDP), lấp đầy order backlog kỷ lục."
        if slug in ("ba", "gd", "ge", "air", "pltr", "spcx"):
            return 2, f"Đơn hàng quốc phòng, tên lửa, vệ tinh và phần mềm chiến trường AI tăng tốc cùng ngân sách an ninh."
        if cat == "Năng lượng & Dầu khí" or is_gold or slug in ("mp", "uamy"):
            return 2, f"Căng thẳng địa chính trị nâng giá bảo chứng năng lượng ngoài Nga, vàng trú ẩn và khoáng sản chiến lược."
        if cat == "Hàng không" or slug in ("bkng", "abnb", "rcl"):
            return -2, f"Nguy cơ đóng cửa không phận, phụ phí bảo hiểm chiến tranh và tâm lý e ngại du lịch quốc tế."
        if cat == "Bán dẫn & Phần cứng":
            return -2, f"Chuỗi cung ứng phụ thuộc lớn vào công suất đúc chip và đóng gói tại Đài Loan/Hàn Quốc."
        return 0, f"Tác động trực tiếp thấp trừ khi xung đột lan rộng thành suy thoái thương mại toàn cầu."

    # 7. ai_capex_slowdown
    if sc_id == "ai_capex_slowdown":
        if slug in ("nvda", "tsm", "skhy", "mu", "avgo", "amd", "lrcx", "amat", "mrvl", "dell", "crwv", "nbis", "orcl"):
            return -3, f"Rủi ro trực diện nhất nếu Hyperscalers tạm dừng tốc độ tăng CapEx AI để tiêu hóa công suất phần cứng."
        if slug in ("msft", "meta", "goog", "amzn", "gev", "enr1n", "abb", "mtrs", "spcx", "ant", "pltr", "atcob"):
            return -2, f"Đơn hàng hạ tầng điện/làm mát/cloud AI giảm tốc hoặc áp lực khấu hao tài sản GPU cao khiến định giá nén lại."
        if cat in ("Y tế & Dược phẩm", "Tiêu dùng & Bán lẻ", "Năng lượng & Dầu khí") or slug in ("shba", "nem", "lug"):
            return 1, f"Dòng tiền tổ chức có xu hướng xoay vòng sang nhóm phòng thủ tạo tiền mặt ổn định khi cơn sốt CapEx AI hạ nhiệt."
        return 0, f"Ít phụ thuộc vào chu kỳ đầu tư máy chủ trung tâm dữ liệu AI."

    # 8. credit_recession
    if sc_id == "credit_recession":
        if is_pharma or is_insurer or cat == "Quốc phòng & An ninh" or is_gold:
            return 2, f"Nhu cầu thiết yếu hoặc hợp đồng chính phủ giúp doanh thu và dòng tiền đứng vững xuyên suy thoái."
        if slug in ("cost", "wmt", "axfo", "ko", "pep", "mcd", "apotea"):
            return 2, f"Hàng thiết yếu và bán lẻ giá trị hưởng lợi xu hướng thắt chặt chi tiêu (trade-down) của người tiêu dùng."
        if cat == "Hàng không" or is_fintech_credit or slug in ("c", "bac", "wfc", "dbk", "rcl", "anf", "lulu", "f", "gm", "ba", "crwv", "ssabb", "fcx"):
            return -2, f"Nhu cầu chu kỳ giảm mạnh kết hợp nợ vay cao hoặc gia tăng trích lập dự phòng rủi ro tín dụng."
        if is_bank:
            return -1, f"Suy thoái kéo tăng nợ xấu (NPL) và chững tăng trưởng tín dụng, dù đệm vốn CET1 dày giúp chống đỡ."
        return -1, f"Tăng trưởng doanh thu chậm lại do ngân sách doanh nghiệp và người tiêu dùng thắt chặt."

    # 9. usd_surge
    if sc_id == "usd_surge":
        if is_eu or slug in ("tsm", "skhy", "cnq", "grab"):
            return 2, f"Doanh thu hoặc định giá sản phẩm gắn chặt USD trong khi phần lớn chi phí/niêm yết bằng nội tệ ngoài Mỹ giúp biên quy đổi mở rộng."
        if is_us and cat in ("Công nghệ & AI", "Phần mềm & Nền tảng", "Bán dẫn & Phần cứng", "Tiêu dùng & Bán lẻ", "Y tế & Dược phẩm"):
            return -1, f"Tỷ trọng doanh thu quốc tế đáng kể chịu lực cản quy đổi tỷ giá (FX headwind) khi báo cáo bằng USD."
        return 0, f"Cơ cấu doanh thu và chi phí cân bằng tương đối theo đồng tiền báo cáo chính."

    # 10. crypto_policy
    if sc_id == "crypto_policy":
        if slug in ("crcl", "coin", "hood", "etor"):
            return 3, f"Tác động trực tiếp hàng đầu từ khung pháp lý Stablecoin/Crypto (GENIUS Act/MiCA) và thanh khoản thị trường tài sản số."
        if slug in ("sofi", "v", "ma", "klar", "nvda", "tsla", "amd", "grab"):
            return 1, f"Hưởng lợi gián tiếp từ tích hợp thanh toán stablecoin xuyên biên giới hoặc nhu cầu hạ tầng phần cứng/hệ sinh thái."
        return 0, f"Hoạt động kinh doanh cốt lõi không phụ thuộc trực tiếp vào chính sách tài sản số."

    return 0, "Tác động cân bằng hoặc không trọng yếu."


def main():
    stocks, orig12, raw_map, res_map = load_all_stocks()
    items = []
    scenario_ids = [s["id"] for s in SCENARIOS]

    for st in stocks:
        slug = st["slug"]
        raw = raw_map.get(slug)
        res = res_map.get(slug)
        om = orig12.get(slug)
        scores = {}
        ov = COMPANY_OVERRIDES.get(slug, {})
        for sc_id in scenario_ids:
            if sc_id in ov:
                s_val, r_txt = ov[sc_id]
            else:
                s_val, r_txt = default_score_and_reason(st, sc_id, raw, res, om)
            scores[sc_id] = {
                "score": clamp_score(s_val),
                "reason": r_txt.replace("\u2014", "-").replace("\u2013", "-"),
            }
        items.append({
            "slug": slug,
            "symbol": st["symbol"],
            "name": st["name"],
            "category": st["category"],
            "sub_sector": st.get("sub_sector") or st["category"],
            "lynch_type": st.get("lynch_type") or "",
            "currency": st.get("currency") or "USD",
            "price": st.get("price"),
            "score_avg": st.get("score_avg"),
            "ev_upside": st.get("ev_upside"),
            "is_original": bool(st.get("is_original")),
            "scores": scores,
        })

    matrix_obj = {
        "total_stocks": len(items),
        "scenarios": SCENARIOS,
        "stocks": items,
    }
    MATRIX_OUT.write_text(json.dumps(matrix_obj, ensure_ascii=False, indent=2), encoding="utf-8")

    # Render interactive Dark-Mode-default Macro Dashboard HTML
    payload_json = json.dumps(matrix_obj, ensure_ascii=False).replace("</", "<\\/")
    sc_buttons_html = "\n".join(
        f'<button class="sc-btn{" active" if i == 0 else ""}" data-sc="{html.escape(s["id"])}" type="button">'
        f'<strong>{html.escape(s["short"])}</strong><span>{html.escape(s["badge"])}</span></button>'
        for i, s in enumerate(SCENARIOS)
    )
    sector_options = sorted({x["category"] for x in items})
    sector_opt_html = '<option value="all">Tất cả 11 Ngành (135 mã)</option>' + "".join(
        f'<option value="{html.escape(c)}">{html.escape(c)}</option>' for c in sector_options
    )

    html_doc = f"""<!DOCTYPE html>
<html lang="vi" class="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Dashboard Tác động Vĩ mô &amp; Chính sách lên Danh mục Cổ phiếu (10 Kịch bản × 135 Mã)</title>
  <style>
    :root {{
      --bg-page: #f8fafc;
      --bg-card: #ffffff;
      --bg-subtle: #f1f5f9;
      --border: #e2e8f0;
      --border-strong: #cbd5e1;
      --fg: #0f172a;
      --muted: #475569;
      --primary: #0284c7;
      --primary-soft: #e0f2fe;
      --success: #059669;
      --success-soft: rgba(5, 150, 105, 0.14);
      --warning: #b45309;
      --warning-soft: rgba(180, 83, 9, 0.14);
      --error: #dc2626;
      --error-soft: rgba(220, 38, 38, 0.14);
      --shadow: 0 1px 3px rgba(15, 23, 42, 0.06);
    }}
    html.dark {{
      color-scheme: dark;
      --bg-page: #020617;
      --bg-card: #0f172a;
      --bg-subtle: #1e293b;
      --border: #1e293b;
      --border-strong: #334155;
      --fg: #f8fafc;
      --muted: #94a3b8;
      --primary: #38bdf8;
      --primary-soft: rgba(56, 189, 248, 0.15);
      --success: #10b981;
      --success-soft: rgba(16, 185, 129, 0.16);
      --warning: #f59e0b;
      --warning-soft: rgba(245, 158, 11, 0.16);
      --error: #ef4444;
      --error-soft: rgba(239, 68, 68, 0.16);
      --shadow: 0 2px 6px rgba(0, 0, 0, 0.45);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0; font-family: system-ui, -apple-system, 'Segoe UI', Roboto, Arial, sans-serif;
      background: var(--bg-page); color: var(--fg); line-height: 1.55; font-size: 14.5px;
    }}
    a {{ color: var(--primary); text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}

    .topbar {{
      position: sticky; top: 0; z-index: 40;
      background: var(--bg-card); border-bottom: 1px solid var(--border); box-shadow: var(--shadow);
    }}
    .topbar-inner {{
      max-width: 1380px; margin: 0 auto; padding: 12px 20px;
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px;
    }}
    .brand {{ display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }}
    .badge {{
      padding: 4px 10px; border-radius: 6px; font-size: 11.5px; font-weight: 800;
      background: linear-gradient(135deg, #0284c7, #10b981); color: #ffffff;
    }}
    .brand-title {{ font-weight: 800; font-size: 15px; }}
    .actions {{ display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }}
    .btn {{
      border: 1px solid var(--border-strong); background: var(--bg-card); color: var(--fg);
      padding: 7px 12px; border-radius: 8px; font-size: 12.5px; font-weight: 600; cursor: pointer;
      display: inline-flex; align-items: center; gap: 6px; text-decoration: none;
    }}
    .btn:hover {{ background: var(--bg-subtle); text-decoration: none; }}
    .btn-primary {{ background: var(--primary); border-color: var(--primary); color: #ffffff; }}
    html.dark .btn-primary {{ color: #020617; }}

    .wrap {{ max-width: 1380px; margin: 0 auto; padding: 20px 20px 80px; display: flex; flex-direction: column; gap: 20px; }}
    .card {{
      background: var(--bg-card); border: 1px solid var(--border); border-radius: 14px;
      padding: 20px 22px; box-shadow: var(--shadow);
    }}
    .hero h1 {{ margin: 0 0 8px; font-size: clamp(21px, 2.5vw, 28px); line-height: 1.25; }}
    .hero p {{ margin: 0; color: var(--muted); font-size: 14px; }}

    .port-bar {{ display: flex; flex-wrap: wrap; gap: 10px; align-items: center; justify-content: space-between; margin-bottom: 12px; }}
    .preset-row {{ display: flex; flex-wrap: wrap; gap: 7px; margin-bottom: 12px; }}
    .chip-picker {{
      display: flex; flex-wrap: wrap; gap: 6px; max-height: 168px; overflow-y: auto;
      padding: 10px; border: 1px solid var(--border); border-radius: 10px; background: var(--bg-subtle);
    }}
    .tk-chip {{
      padding: 4px 9px; border-radius: 7px; font-size: 11.8px; font-weight: 700; cursor: pointer;
      border: 1px solid var(--border-strong); background: var(--bg-card); color: var(--muted);
      transition: all 0.12s ease;
    }}
    .tk-chip:hover {{ color: var(--fg); border-color: var(--primary); }}
    .tk-chip.picked {{ background: var(--primary-soft); color: var(--primary); border-color: var(--primary); }}

    .diag-grid {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; margin: 14px 0; }}
    @media (max-width: 860px) {{ .diag-grid {{ grid-template-columns: 1fr; }} }}
    .diag-box {{ background: var(--bg-subtle); border: 1px solid var(--border-strong); border-left: 4px solid var(--primary); border-radius: 10px; padding: 12px 14px; }}
    .diag-box.pos {{ border-left-color: var(--success); }}
    .diag-box.neg {{ border-left-color: var(--error); }}
    .diag-box small {{ display: block; font-size: 11px; text-transform: uppercase; font-weight: 700; color: var(--muted); }}
    .diag-box strong {{ display: block; font-size: 16px; margin: 3px 0; }}
    .diag-box span {{ font-size: 12.2px; color: var(--muted); }}

    .tabs {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 16px; border-bottom: 1px solid var(--border); padding-bottom: 12px; }}
    .tab-btn {{
      padding: 9px 15px; border-radius: 9px; border: 1px solid var(--border-strong);
      background: var(--bg-subtle); color: var(--fg); font-size: 13px; font-weight: 700; cursor: pointer;
    }}
    .tab-btn.active {{ background: var(--primary); border-color: var(--primary); color: #ffffff; }}
    html.dark .tab-btn.active {{ color: #020617; }}
    .tab-pane {{ display: none; }}
    .tab-pane.active {{ display: block; }}

    .sc-grid {{ display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 8px; margin-bottom: 16px; }}
    @media (max-width: 1020px) {{ .sc-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
    .sc-btn {{
      text-align: left; padding: 9px 11px; border-radius: 10px; border: 1px solid var(--border-strong);
      background: var(--bg-subtle); color: var(--fg); cursor: pointer; display: flex; flex-direction: column; gap: 2px;
    }}
    .sc-btn strong {{ font-size: 12.8px; }}
    .sc-btn span {{ font-size: 11px; color: var(--muted); }}
    .sc-btn.active {{ background: var(--primary-soft); border-color: var(--primary); outline: 1px solid var(--primary); }}
    .sc-btn.active strong {{ color: var(--primary); }}

    .callout {{ border-left: 4px solid var(--primary); background: var(--primary-soft); border-radius: 9px; padding: 14px 16px; margin-bottom: 16px; }}
    .callout h3 {{ margin: 0 0 6px; font-size: 16.5px; }}
    .callout p {{ margin: 0 0 6px; font-size: 13.5px; }}

    .svg-box {{ border: 1px solid var(--border-strong); border-radius: 12px; padding: 14px; background: var(--bg-subtle); margin-bottom: 18px; }}
    .svg-head {{ display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 10px; }}
    .svg-box svg {{ width: 100%; height: auto; display: block; border-radius: 8px; }}

    .dual-tables {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }}
    @media (max-width: 960px) {{ .dual-tables {{ grid-template-columns: 1fr; }} }}
    .table-wrap {{ overflow-x: auto; border: 1px solid var(--border); border-radius: 10px; max-height: 540px; overflow-y: auto; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 12.6px; text-align: left; }}
    thead {{ background: var(--bg-subtle); position: sticky; top: 0; z-index: 2; border-bottom: 1px solid var(--border-strong); }}
    th, td {{ padding: 8px 10px; border-bottom: 1px solid var(--border); vertical-align: top; }}
    tbody tr:hover {{ background: var(--bg-subtle); }}

    .imp-pill {{ display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11.2px; font-weight: 800; white-space: nowrap; }}
    .imp-p3 {{ background: rgba(16, 185, 129, 0.24); color: var(--success); }}
    .imp-p2 {{ background: rgba(16, 185, 129, 0.14); color: var(--success); }}
    .imp-p1 {{ background: rgba(56, 189, 248, 0.16); color: var(--primary); }}
    .imp-0  {{ background: rgba(148, 163, 184, 0.16); color: var(--muted); }}
    .imp-n1 {{ background: rgba(245, 158, 11, 0.18); color: var(--warning); }}
    .imp-n2 {{ background: rgba(239, 68, 68, 0.16); color: var(--error); }}
    .imp-n3 {{ background: rgba(239, 68, 68, 0.28); color: var(--error); }}

    .combo-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; margin-bottom: 14px; }}
    @media (max-width: 820px) {{ .combo-grid {{ grid-template-columns: 1fr; }} }}
    .combo-item {{ background: var(--bg-subtle); border: 1px solid var(--border); border-radius: 10px; padding: 10px 12px; display: flex; align-items: center; gap: 10px; }}
    .combo-item label {{ flex: 1; font-weight: 700; font-size: 12.8px; cursor: pointer; display: flex; align-items: center; gap: 8px; }}
    .combo-item input[type="range"] {{ width: 110px; accent-color: var(--primary); }}
    .combo-val {{ width: 42px; text-align: right; font-weight: 800; font-size: 12px; color: var(--primary); }}

    .search-inp, .sel-inp {{
      padding: 8px 11px; border-radius: 8px; border: 1px solid var(--border-strong);
      background: var(--bg-card); color: var(--fg); font-size: 13px; font-weight: 600;
    }}
    .heat-cell {{ text-align: center; font-weight: 800; font-size: 12px; border-radius: 4px; cursor: help; }}
    #tooltip {{
      position: fixed; z-index: 90; pointer-events: none; display: none; max-width: 340px;
      padding: 8px 11px; border-radius: 8px; border: 1px solid var(--border-strong);
      background: var(--bg-card); color: var(--fg); box-shadow: 0 8px 20px rgba(0, 0, 0, 0.25); font-size: 12px;
    }}
  </style>
</head>
<body>
  <div id="tooltip"></div>
  <header class="topbar">
    <div class="topbar-inner">
      <div class="brand">
        <span class="badge">RAY DALIO ALL-WEATHER · 135 MÃ</span>
        <span class="brand-title">Dashboard Tác động Vĩ mô &amp; Chính sách lên Danh mục Đầu tư</span>
      </div>
      <div class="actions">
        <a class="btn" href="../index.html">&lt;- Thư viện Cổ phiếu</a>
        <button class="btn" id="btn-theme" type="button">Đổi Sáng / Tối</button>
      </div>
    </div>
  </header>

  <main class="wrap">
    <section class="card hero">
      <h1>Mô phỏng Ảnh hưởng Vĩ mô, Thuế quan, Bầu cử &amp; Chính sách (Có lợi vs. Có hại)</h1>
      <p>
        Đánh giá trực diện mức độ hưởng lợi (<strong>+1 đến +3</strong>) hay chịu tổn thương (<strong>-1 đến -3</strong>) của toàn bộ <strong>135 cổ phiếu</strong> (và riêng <strong>Danh mục bạn đang nắm giữ</strong>) trước các cú sốc lãi suất Fed, chiến tranh thương mại, thuế quan IEEPA/232, bầu cử Quốc hội Mỹ, lạm phát giá dầu, tái vũ trang NATO, chững CapEx AI, suy thoái tín dụng, tỷ giá USD và chính sách Crypto.
      </p>
    </section>

    <section class="card" id="portfolio-section">
      <div class="port-bar">
        <div>
          <strong style="font-size:16px;">1. Danh mục Cổ phiếu Tôi Đang Nắm Giữ (<span id="picked-count">0</span> mã được chọn)</strong>
          <div style="font-size:12.5px;color:var(--muted);">Chọn các mã bạn nắm giữ (tự động lưu trên trình duyệt) để stress-test riêng danh mục của bạn và tìm mã phòng vệ bổ sung.</div>
        </div>
        <div class="actions">
          <button class="btn btn-primary" id="btn-scope-toggle" type="button">Đang xem: Toàn bộ 135 mã</button>
        </div>
      </div>

      <div class="preset-row">
        <input id="pick-search" class="search-inp" type="search" placeholder="Lọc mã thêm vào danh mục (VD: NVDA, CRCL, JPM, AAPL)..." style="min-width:240px;" />
        <button class="btn" onclick="applyPortPreset('orig13')" type="button">13 Mã Gốc</button>
        <button class="btn" onclick="applyPortPreset('ai')" type="button">AI &amp; Bán dẫn</button>
        <button class="btn" onclick="applyPortPreset('fin')" type="button">Ngân hàng &amp; Crypto</button>
        <button class="btn" onclick="applyPortPreset('def_energy')" type="button">Quốc phòng &amp; Năng lượng</button>
        <button class="btn" onclick="applyPortPreset('defensive')" type="button">Phòng thủ Y tế &amp; Bán lẻ</button>
        <button class="btn" onclick="applyPortPreset('clear')" type="button">Xóa chọn</button>
      </div>

      <div class="chip-picker" id="chip-picker"></div>

      <div id="portfolio-diagnostic" style="display:none;margin-top:16px;">
        <div class="diag-grid" id="diag-cards"></div>
        <div class="svg-box">
          <div class="svg-head">
            <strong style="font-size:14px;">Sức bền Danh mục Nắm giữ qua 10 Kịch bản Vĩ mô (Điểm Ròng Trung bình -3 -&gt; +3)</strong>
            <button class="btn" onclick="exportSVG('svg-portfolio-stress','portfolio-macro-stress.svg')" type="button">Tải SVG</button>
          </div>
          <div id="wrap-portfolio-stress"></div>
        </div>
      </div>
    </section>

    <section class="card">
      <div class="tabs">
        <button class="tab-btn active" data-tab="tab-single" type="button">Phân tích Sâu từng Biến cố Vĩ mô</button>
        <button class="tab-btn" data-tab="tab-multi" type="button">Kết hợp Nhiều Cú sốc Đồng thời (Multi-Shock)</button>
        <button class="tab-btn" data-tab="tab-heatmap" type="button">Ma trận Nhiệt 10 Kịch bản × Toàn Thư viện</button>
      </div>

      <div style="display:flex;flex-wrap:wrap;gap:10px;margin-bottom:14px;align-items:center;">
        <input id="filter-text" class="search-inp" type="search" placeholder="Tìm cổ phiếu trong bảng..." style="min-width:220px;flex:1;" />
        <select id="filter-sector" class="sel-inp">{sector_opt_html}</select>
      </div>

      <div class="tab-pane active" id="tab-single">
        <div class="sc-grid" id="sc-buttons">{sc_buttons_html}</div>
        <div class="callout" id="sc-summary-box"></div>
        <div class="svg-box">
          <div class="svg-head">
            <strong style="font-size:14px;" id="sec-chart-title">Mức độ Tác động Trung bình theo 11 Nhóm Ngành (-3 -&gt; +3)</strong>
            <button class="btn" onclick="exportSVG('svg-sector-impact','macro-sector-impact.svg')" type="button">Tải SVG</button>
          </div>
          <div id="wrap-sector-impact"></div>
        </div>
        <div class="dual-tables">
          <div>
            <h3 style="margin:0 0 8px;color:var(--success);">Nhóm Hưởng lợi (+3 đến +1) · <span id="cnt-win">0</span> mã</h3>
            <div class="table-wrap">
              <table>
                <thead><tr><th>Mã &amp; Ngành</th><th>Tác động</th><th>8HT / EV</th><th>Cơ chế Truyền dẫn Vĩ mô</th></tr></thead>
                <tbody id="tbl-winners"></tbody>
              </table>
            </div>
          </div>
          <div>
            <h3 style="margin:0 0 8px;color:var(--error);">Nhóm Chịu bất lợi (-3 đến -1) · <span id="cnt-lose">0</span> mã</h3>
            <div class="table-wrap">
              <table>
                <thead><tr><th>Mã &amp; Ngành</th><th>Tác động</th><th>8HT / EV</th><th>Cơ chế Chịu Rủi ro</th></tr></thead>
                <tbody id="tbl-losers"></tbody>
              </table>
            </div>
          </div>
        </div>
      </div>

      <div class="tab-pane" id="tab-multi">
        <div class="preset-row">
          <button class="btn btn-primary" onclick="applyMacroCombo('stagflation')" type="button">Kịch bản Stagflation (Dầu + Fed Hike + Thuế quan)</button>
          <button class="btn" onclick="applyMacroCombo('soft_landing')" type="button">Kịch bản Hạ cánh Mềm (Fed Cut + USD yếu)</button>
          <button class="btn" onclick="applyMacroCombo('geopolitics_ai_pause')" type="button">Sốc Địa chính trị + Chững CapEx AI</button>
          <button class="btn" onclick="applyMacroCombo('election_crypto')" type="button">Chính sách Mỹ + Bùng nổ Crypto/Stablecoin</button>
        </div>
        <div class="combo-grid" id="combo-controls"></div>
        <div class="svg-box">
          <div class="svg-head">
            <strong style="font-size:14px;">Top Cổ phiếu Hưởng lợi Lớn nhất vs. Tổn thương Lớn nhất trong Tổ hợp Vĩ mô</strong>
            <button class="btn" onclick="exportSVG('svg-multi-shock','macro-multi-shock.svg')" type="button">Tải SVG</button>
          </div>
          <div id="wrap-multi-shock"></div>
        </div>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Mã Cổ phiếu</th><th>Ngành</th><th>8HT / EV</th><th>Điểm Tổng hợp</th><th>Cú sốc Ảnh hưởng Chính</th></tr></thead>
            <tbody id="tbl-multi"></tbody>
          </table>
        </div>
      </div>

      <div class="tab-pane" id="tab-heatmap">
        <div class="table-wrap" style="max-height:680px;">
          <table id="tbl-heatmap"></table>
        </div>
      </div>
    </section>
  </main>

  <script id="macro-matrix-data" type="application/json">{payload_json}</script>
  <script>
    (function () {{
      var M = JSON.parse(document.getElementById("macro-matrix-data").textContent);
      var activeSc = (window.location.hash || "").replace("#", "");
      if (!M.scenarios.some(function (s) {{ return s.id === activeSc; }})) activeSc = M.scenarios[0].id;
      var onlyPortfolio = false;
      var picked = [];
      try {{
        if (localStorage.getItem("tvcp_theme") === "light") document.documentElement.classList.remove("dark");
        var saved = JSON.parse(localStorage.getItem("tvcp_my_portfolio") || "[]");
        if (Array.isArray(saved)) picked = saved;
      }} catch (e) {{}}

      function theme() {{
        var d = document.documentElement.classList.contains("dark");
        return {{
          dark: d, bg: d ? "#0f172a" : "#ffffff", subtle: d ? "#1e293b" : "#f1f5f9",
          border: d ? "#334155" : "#cbd5e1", fg: d ? "#f8fafc" : "#0f172a", muted: d ? "#94a3b8" : "#475569",
          pos: d ? "#10b981" : "#059669", neg: d ? "#ef4444" : "#dc2626", primary: d ? "#38bdf8" : "#0284c7", warn: d ? "#f59e0b" : "#b45309"
        }};
      }}
      function esc(s) {{ return String(s || "").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;"); }}
      function fmtN(v, d) {{ return Number(v).toLocaleString("vi-VN", {{ minimumFractionDigits: d, maximumFractionDigits: d }}); }}
      function svgWrap(id, w, h, inner, T) {{
        return '<svg id="' + id + '" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + w + ' ' + h + '" width="' + w + '" height="' + h + '" style="background:' + T.bg + ';font-family:system-ui,-apple-system,sans-serif;">' + inner + '</svg>';
      }}
      window.exportSVG = function (svgId, filename) {{
        var svg = document.getElementById(svgId);
        if (!svg) return;
        var xml = new XMLSerializer().serializeToString(svg);
        var blob = new Blob(['<?xml version="1.0" encoding="UTF-8"?>\\n' + xml], {{ type: "image/svg+xml;charset=utf-8" }});
        var u = URL.createObjectURL(blob);
        var a = document.createElement("a"); a.href = u; a.download = filename; document.body.appendChild(a); a.click(); a.remove();
        setTimeout(function () {{ URL.revokeObjectURL(u); }}, 1000);
      }};

      function savePicked() {{
        try {{ localStorage.setItem("tvcp_my_portfolio", JSON.stringify(picked)); }} catch (e) {{}}
      }}

      function impPill(v) {{
        var cls = v >= 3 ? "imp-p3" : (v === 2 ? "imp-p2" : (v === 1 ? "imp-p1" : (v === 0 ? "imp-0" : (v === -1 ? "imp-n1" : (v === -2 ? "imp-n2" : "imp-n3")))));
        var lbl = v > 0 ? ("+" + v + " Có lợi") : (v < 0 ? (v + " Có hại") : "0 Trung tính");
        return '<span class="imp-pill ' + cls + '">' + lbl + '</span>';
      }}

      function getFilteredStocks() {{
        var q = (document.getElementById("filter-text").value || "").trim().toLowerCase();
        var sec = document.getElementById("filter-sector").value;
        return M.stocks.filter(function (s) {{
          if (onlyPortfolio && picked.length && picked.indexOf(s.slug) === -1) return false;
          if (sec !== "all" && s.category !== sec) return false;
          if (q && (s.symbol + " " + s.name + " " + s.sub_sector + " " + s.category).toLowerCase().indexOf(q) === -1) return false;
          return true;
        }});
      }}

      function renderChipPicker() {{
        var q = (document.getElementById("pick-search").value || "").trim().toLowerCase();
        var box = document.getElementById("chip-picker");
        var htmlArr = [];
        M.stocks.forEach(function (s) {{
          if (q && (s.symbol + " " + s.name + " " + s.category).toLowerCase().indexOf(q) === -1) return;
          var isP = picked.indexOf(s.slug) !== -1;
          htmlArr.push('<button type="button" class="tk-chip' + (isP ? ' picked' : '') + '" data-slug="' + esc(s.slug) + '" title="' + esc(s.name + ' (' + s.category + ')') + '">' + esc(s.symbol) + (isP ? ' ✓' : '') + '</button>');
        }});
        box.innerHTML = htmlArr.join("");
        document.getElementById("picked-count").textContent = picked.length;
        var scopeBtn = document.getElementById("btn-scope-toggle");
        if (onlyPortfolio && picked.length) {{
          scopeBtn.textContent = "Đang lọc: Danh mục (" + picked.length + " mã)";
        }} else {{
          onlyPortfolio = false;
          scopeBtn.textContent = "Đang xem: Toàn bộ 135 mã";
        }}
        box.querySelectorAll(".tk-chip").forEach(function (btn) {{
          btn.addEventListener("click", function () {{
            var sl = btn.getAttribute("data-slug");
            var idx = picked.indexOf(sl);
            if (idx === -1) picked.push(sl); else picked.splice(idx, 1);
            savePicked();
            if (picked.length === 0) onlyPortfolio = false;
            renderAll();
          }});
        }});
      }}

      function renderPortfolioDiag() {{
        var wrap = document.getElementById("portfolio-diagnostic");
        if (!picked.length) {{ wrap.style.display = "none"; return; }}
        wrap.style.display = "block";
        var myStocks = M.stocks.filter(function (s) {{ return picked.indexOf(s.slug) !== -1; }});
        var avgs = M.scenarios.map(function (sc) {{
          var sum = 0;
          myStocks.forEach(function (s) {{ sum += (s.scores[sc.id] ? s.scores[sc.id].score : 0); }});
          return {{ id: sc.id, short: sc.short, title: sc.title, avg: sum / Math.max(1, myStocks.length) }};
        }});
        var sorted = avgs.slice().sort(function (a, b) {{ return a.avg - b.avg; }});
        var worst = sorted[0];
        var best = sorted[sorted.length - 1];

        // Find top 5 hedge candidates not already in picked with +2/+3 on worst scenario and high 8HT score
        var hedges = M.stocks.filter(function (s) {{
          return picked.indexOf(s.slug) === -1 && s.scores[worst.id] && s.scores[worst.id].score >= 2;
        }}).sort(function (a, b) {{
          var sa = a.scores[worst.id].score * 10 + (a.score_avg || 6);
          var sb = b.scores[worst.id].score * 10 + (b.score_avg || 6);
          return sb - sa;
        }}).slice(0, 5);

        var hedgeLinks = hedges.map(function (h) {{
          return '<a href="../' + esc(h.slug) + '/index.html"><strong>' + esc(h.symbol) + '</strong> (+' + h.scores[worst.id].score + ')</a>';
        }}).join(" · ");

        document.getElementById("diag-cards").innerHTML =
          '<div class="diag-box neg"><small>Điểm yếu Vĩ mô Lớn nhất của Danh mục</small><strong>' + esc(worst.short) + ' (' + (worst.avg >= 0 ? "+" : "") + fmtN(worst.avg, 2) + ')</strong><span>Đây là cú sốc gây tổn thương trung bình nặng nhất cho các mã bạn đang giữ.</span></div>' +
          '<div class="diag-box pos"><small>Gió thuận Vĩ mô Mạnh nhất</small><strong>' + esc(best.short) + ' (' + (best.avg >= 0 ? "+" : "") + fmtN(best.avg, 2) + ')</strong><span>Danh mục hiện tại hưởng lợi tốt nhất trong môi trường này.</span></div>' +
          '<div class="diag-box"><small>Gợi ý Mã Phòng vệ Bổ sung (Hedge All-Weather)</small><strong>' + (hedges.length ? hedgeLinks : "Danh mục đã cân bằng tốt") + '</strong><span>Các mã ngoài danh mục có điểm +2/+3 ngay khi kịch bản xấu nhất xảy ra.</span></div>';

        // Render diverging bar SVG
        var T = theme(), W = 1040, H = 320, cx = 560, maxBar = 360;
        var inner = '<text x="20" y="24" fill="' + T.fg + '" font-size="13.5" font-weight="700">Điểm Sức bền Trung bình của Danh mục (' + myStocks.length + ' mã) qua 10 Kịch bản Vĩ mô</text>';
        inner += '<line x1="' + cx + '" y1="42" x2="' + cx + '" y2="' + (H - 18) + '" stroke="' + T.border + '" stroke-width="1.5"/>';
        avgs.forEach(function (r, i) {{
          var y = 46 + i * 26;
          var bw = Math.max(4, (Math.abs(r.avg) / 3) * maxBar);
          var col = r.avg >= 0 ? T.pos : T.neg;
          var xB = r.avg >= 0 ? cx : (cx - bw);
          inner += '<text x="20" y="' + (y + 14) + '" fill="' + T.fg + '" font-size="11.5" font-weight="600">' + esc(r.short) + '</text>';
          inner += '<rect class="interactive-node" data-tip="' + esc(r.title + ': ' + fmtN(r.avg, 2) + '/3') + '" x="' + xB + '" y="' + y + '" width="' + bw + '" height="18" rx="4" fill="' + col + '"/>';
          inner += '<text x="' + (r.avg >= 0 ? (cx + bw + 8) : (cx - bw - 8)) + '" y="' + (y + 13) + '" text-anchor="' + (r.avg >= 0 ? "start" : "end") + '" fill="' + col + '" font-size="11" font-weight="800">' + (r.avg >= 0 ? "+" : "") + fmtN(r.avg, 2) + '</text>';
        }});
        document.getElementById("wrap-portfolio-stress").innerHTML = svgWrap("svg-portfolio-stress", W, H, inner, T);
      }}

      function renderSingleScenario() {{
        var scObj = M.scenarios.filter(function (s) {{ return s.id === activeSc; }})[0] || M.scenarios[0];
        document.querySelectorAll("#sc-buttons .sc-btn").forEach(function (b) {{
          b.classList.toggle("active", b.getAttribute("data-sc") === scObj.id);
        }});
        document.getElementById("sc-summary-box").innerHTML =
          '<h3>' + esc(scObj.title) + '</h3>' +
          '<p>' + esc(scObj.summary) + '</p>' +
          '<p style="margin:0;color:var(--muted);"><strong>Lăng kính Ray Dalio:</strong> ' + esc(scObj.dalio_lens) + '</p>';

        var rows = getFilteredStocks();
        // Compute sector averages across all 135 (or filtered if portfolio active)
        var baseSet = (onlyPortfolio && picked.length) ? M.stocks.filter(function (s) {{ return picked.indexOf(s.slug) !== -1; }}) : M.stocks;
        var secMap = {{}};
        baseSet.forEach(function (s) {{
          if (!secMap[s.category]) secMap[s.category] = {{ sum: 0, n: 0 }};
          secMap[s.category].sum += s.scores[scObj.id].score;
          secMap[s.category].n += 1;
        }});
        var secArr = Object.keys(secMap).map(function (k) {{
          return {{ cat: k, avg: secMap[k].sum / secMap[k].n, n: secMap[k].n }};
        }}).sort(function (a, b) {{ return b.avg - a.avg; }});

        var T = theme(), W = 1040, H = Math.max(260, 56 + secArr.length * 27), cx = 560, maxBar = 360;
        var inner = '<text x="20" y="24" fill="' + T.fg + '" font-size="13.5" font-weight="700">' + esc(scObj.short) + ': Tác động Trung bình theo Nhóm Ngành (-3 -&gt; +3)</text>';
        inner += '<line x1="' + cx + '" y1="40" x2="' + cx + '" y2="' + (H - 16) + '" stroke="' + T.border + '" stroke-width="1.5"/>';
        secArr.forEach(function (r, i) {{
          var y = 46 + i * 26;
          var bw = Math.max(4, (Math.abs(r.avg) / 3) * maxBar);
          var col = r.avg > 0.15 ? T.pos : (r.avg < -0.15 ? T.neg : T.warn);
          var xB = r.avg >= 0 ? cx : (cx - bw);
          inner += '<text x="20" y="' + (y + 14) + '" fill="' + T.fg + '" font-size="11.5" font-weight="600">' + esc(r.cat + ' (' + r.n + ')') + '</text>';
          inner += '<rect class="interactive-node" data-tip="' + esc(r.cat + ': ' + fmtN(r.avg, 2)) + '" x="' + xB + '" y="' + y + '" width="' + bw + '" height="18" rx="4" fill="' + col + '"/>';
          inner += '<text x="' + (r.avg >= 0 ? (cx + bw + 8) : (cx - bw - 8)) + '" y="' + (y + 13) + '" text-anchor="' + (r.avg >= 0 ? "start" : "end") + '" fill="' + col + '" font-size="11" font-weight="800">' + (r.avg >= 0 ? "+" : "") + fmtN(r.avg, 2) + '</text>';
        }});
        document.getElementById("wrap-sector-impact").innerHTML = svgWrap("svg-sector-impact", W, H, inner, T);

        var wins = rows.filter(function (s) {{ return s.scores[scObj.id].score > 0; }}).sort(function (a, b) {{
          return (b.scores[scObj.id].score - a.scores[scObj.id].score) || ((b.score_avg || 0) - (a.score_avg || 0));
        }});
        var loses = rows.filter(function (s) {{ return s.scores[scObj.id].score < 0; }}).sort(function (a, b) {{
          return (a.scores[scObj.id].score - b.scores[scObj.id].score) || ((a.score_avg || 0) - (b.score_avg || 0));
        }});
        document.getElementById("cnt-win").textContent = wins.length;
        document.getElementById("cnt-lose").textContent = loses.length;

        function buildRows(list) {{
          if (!list.length) return '<tr><td colspan="4" style="color:var(--muted);">Không có mã nào trong bộ lọc hiện tại.</td></tr>';
          return list.map(function (s) {{
            var entry = s.scores[scObj.id];
            var evS = s.ev_upside != null ? ((s.ev_upside >= 0 ? "+" : "") + fmtN(s.ev_upside, 1) + "%") : "N/A";
            return '<tr>' +
              '<td><a href="../' + esc(s.slug) + '/index.html"><strong>' + esc(s.symbol) + '</strong></a><br/><span style="font-size:11px;color:var(--muted);">' + esc(s.name + ' · ' + s.category) + '</span></td>' +
              '<td>' + impPill(entry.score) + '</td>' +
              '<td><strong>' + (s.score_avg != null ? fmtN(s.score_avg, 1) : "N/A") + '/10</strong><br/><span style="font-size:11px;color:var(--muted);">EV: ' + evS + '</span></td>' +
              '<td>' + esc(entry.reason) + '</td></tr>';
          }}).join("");
        }}
        document.getElementById("tbl-winners").innerHTML = buildRows(wins);
        document.getElementById("tbl-losers").innerHTML = buildRows(loses);
      }}

      // Tab 2: Multi-Shock Combiner
      var comboWeights = {{ fed_hike: 75, trade_war_tariffs: 100, inflation_oil_shock: 60 }};
      function renderComboControls() {{
        var box = document.getElementById("combo-controls");
        box.innerHTML = M.scenarios.map(function (sc) {{
          var on = comboWeights[sc.id] > 0;
          var w = comboWeights[sc.id] || 0;
          return '<div class="combo-item">' +
            '<label><input type="checkbox" class="cb-chk" data-sc="' + esc(sc.id) + '"' + (on ? ' checked' : '') + ' /> ' + esc(sc.short) + '</label>' +
            '<input type="range" class="cb-rng" data-sc="' + esc(sc.id) + '" min="0" max="100" step="10" value="' + w + '" />' +
            '<span class="combo-val">' + w + '%</span></div>';
        }}).join("");
        box.querySelectorAll(".cb-chk").forEach(function (chk) {{
          chk.addEventListener("change", function () {{
            var id = chk.getAttribute("data-sc");
            comboWeights[id] = chk.checked ? Math.max(50, comboWeights[id] || 80) : 0;
            renderComboControls();
            renderMultiShock();
          }});
        }});
        box.querySelectorAll(".cb-rng").forEach(function (rng) {{
          rng.addEventListener("input", function () {{
            var id = rng.getAttribute("data-sc");
            comboWeights[id] = Number(rng.value) || 0;
            renderComboControls();
            renderMultiShock();
          }});
        }});
      }}

      function renderMultiShock() {{
        var activeIds = Object.keys(comboWeights).filter(function (k) {{ return comboWeights[k] > 0; }});
        var totalW = activeIds.reduce(function (acc, k) {{ return acc + comboWeights[k]; }}, 0) || 100;
        var rows = getFilteredStocks().map(function (s) {{
          var rawSum = 0, topPos = null, topNeg = null;
          activeIds.forEach(function (id) {{
            var w = comboWeights[id] / 100;
            var v = s.scores[id].score * w;
            rawSum += v;
            if (!topPos || v > topPos.v) topPos = {{ id: id, v: v, s: s.scores[id].score, r: s.scores[id].reason }};
            if (!topNeg || v < topNeg.v) topNeg = {{ id: id, v: v, s: s.scores[id].score, r: s.scores[id].reason }};
          }});
          var norm = (rawSum / (totalW / 100));
          var driver = Math.abs((topNeg && topNeg.v) || 0) > Math.abs((topPos && topPos.v) || 0) ? topNeg : topPos;
          return {{ st: s, combined: norm, driver: driver }};
        }}).sort(function (a, b) {{ return b.combined - a.combined; }});

        var topW = rows.slice(0, 7);
        var topL = rows.slice(-7).reverse();
        var chartRows = topW.concat(topL);
        var T = theme(), W = 1040, H = Math.max(280, 56 + chartRows.length * 24), cx = 560, maxBar = 360;
        var inner = '<text x="20" y="24" fill="' + T.fg + '" font-size="13.5" font-weight="700">Phân cực Tổ hợp Cú sốc Vĩ mô: Top Hưởng lợi vs. Top Chịu Thiệt hại</text>';
        inner += '<line x1="' + cx + '" y1="40" x2="' + cx + '" y2="' + (H - 14) + '" stroke="' + T.border + '" stroke-width="1.5"/>';
        chartRows.forEach(function (r, i) {{
          var y = 44 + i * 24;
          var bw = Math.max(4, (Math.min(3, Math.abs(r.combined)) / 3) * maxBar);
          var col = r.combined >= 0 ? T.pos : T.neg;
          var xB = r.combined >= 0 ? cx : (cx - bw);
          inner += '<text x="20" y="' + (y + 13) + '" fill="' + T.fg + '" font-size="11.5" font-weight="700">' + esc(r.st.symbol + ' - ' + r.st.name.slice(0, 32)) + '</text>';
          inner += '<rect x="' + xB + '" y="' + y + '" width="' + bw + '" height="16" rx="4" fill="' + col + '"/>';
          inner += '<text x="' + (r.combined >= 0 ? (cx + bw + 8) : (cx - bw - 8)) + '" y="' + (y + 12) + '" text-anchor="' + (r.combined >= 0 ? "start" : "end") + '" fill="' + col + '" font-size="11" font-weight="800">' + (r.combined >= 0 ? "+" : "") + fmtN(r.combined, 2) + '</text>';
        }});
        document.getElementById("wrap-multi-shock").innerHTML = svgWrap("svg-multi-shock", W, H, inner, T);

        document.getElementById("tbl-multi").innerHTML = rows.map(function (r) {{
          var s = r.st;
          var cCls = r.combined >= 0.4 ? "imp-p2" : (r.combined <= -0.4 ? "imp-n2" : "imp-0");
          var evS = s.ev_upside != null ? ((s.ev_upside >= 0 ? "+" : "") + fmtN(s.ev_upside, 1) + "%") : "N/A";
          return '<tr><td><a href="../' + esc(s.slug) + '/index.html"><strong>' + esc(s.symbol) + '</strong></a><br/><span style="font-size:11px;color:var(--muted);">' + esc(s.name) + '</span></td>' +
            '<td>' + esc(s.category) + '</td><td>' + (s.score_avg != null ? fmtN(s.score_avg, 1) : "N/A") + '/10 · EV ' + evS + '</td>' +
            '<td><span class="imp-pill ' + cCls + '">' + (r.combined >= 0 ? "+" : "") + fmtN(r.combined, 2) + '</span></td>' +
            '<td>' + (r.driver ? esc(r.driver.r) : "-") + '</td></tr>';
        }}).join("");
      }}

      function renderHeatmap() {{
        var rows = getFilteredStocks();
        var hdr = '<thead><tr><th>Mã Cổ phiếu</th>' + M.scenarios.map(function (sc) {{
          return '<th title="' + esc(sc.title) + '">' + esc(sc.short) + '</th>';
        }}).join("") + '</tr></thead>';
        var body = rows.map(function (s) {{
          var cells = M.scenarios.map(function (sc) {{
            var ent = s.scores[sc.id];
            var v = ent.score;
            var bg = v >= 2 ? "rgba(16,185,129,0.28)" : (v === 1 ? "rgba(56,189,248,0.16)" : (v === 0 ? "transparent" : (v === -1 ? "rgba(245,158,11,0.18)" : "rgba(239,68,68,0.28)")));
            var fg = v >= 2 ? "var(--success)" : (v === 1 ? "var(--primary)" : (v === 0 ? "var(--muted)" : (v === -1 ? "var(--warning)" : "var(--error)")));
            return '<td class="heat-cell interactive-node" data-tip="' + esc(s.symbol + ' · ' + sc.short + ': ' + ent.reason) + '" style="background:' + bg + ';color:' + fg + ';">' + (v > 0 ? "+" + v : v) + '</td>';
          }}).join("");
          return '<tr><td><a href="../' + esc(s.slug) + '/index.html"><strong>' + esc(s.symbol) + '</strong></a></td>' + cells + '</tr>';
        }}).join("");
        document.getElementById("tbl-heatmap").innerHTML = hdr + '<tbody>' + body + '</tbody>';
      }}

      function bindTips() {{
        var tip = document.getElementById("tooltip");
        document.querySelectorAll(".interactive-node").forEach(function (el) {{
          el.addEventListener("mousemove", function (e) {{
            var m = el.getAttribute("data-tip");
            if (!m) return;
            tip.textContent = m; tip.style.display = "block";
            tip.style.left = Math.min(e.clientX + 14, window.innerWidth - 355) + "px";
            tip.style.top = Math.min(e.clientY + 14, window.innerHeight - 95) + "px";
          }});
          el.addEventListener("mouseleave", function () {{ tip.style.display = "none"; }});
        }});
      }}

      window.applyPortPreset = function (mode) {{
        if (mode === "clear") {{ picked = []; onlyPortfolio = false; }}
        else if (mode === "orig13") {{ picked = M.stocks.filter(function (s) {{ return s.is_original; }}).map(function (s) {{ return s.slug; }}); onlyPortfolio = true; }}
        else if (mode === "ai") {{ picked = ["nvda","goog","msft","meta","avgo","tsm","skhy","mu","amd","pltr","crwv","nbis","spcx","ant"]; onlyPortfolio = true; }}
        else if (mode === "fin") {{ picked = ["jpm","bac","wfc","v","ma","crcl","coin","hood","sofi","klar"]; onlyPortfolio = true; }}
        else if (mode === "def_energy") {{ picked = ["lmt","rtx","rhmg","saab","kog","xom","cvx","eqnr","sheli","nem","fcx"]; onlyPortfolio = true; }}
        else if (mode === "defensive") {{ picked = ["unh","lly","jnj","abbv","cost","wmt","ko","mcd","axfo"]; onlyPortfolio = true; }}
        savePicked();
        renderAll();
      }};

      window.applyMacroCombo = function (preset) {{
        if (preset === "stagflation") comboWeights = {{ fed_hike: 80, inflation_oil_shock: 100, trade_war_tariffs: 90 }};
        else if (preset === "soft_landing") comboWeights = {{ fed_cut: 100, usd_surge: 0, credit_recession: 0 }};
        else if (preset === "geopolitics_ai_pause") comboWeights = {{ geopolitics_nato: 100, ai_capex_slowdown: 90, trade_war_tariffs: 70 }};
        else if (preset === "election_crypto") comboWeights = {{ us_elections_policy: 90, crypto_policy: 100 }};
        renderComboControls();
        renderMultiShock();
      }};

      function renderAll() {{
        renderChipPicker();
        renderPortfolioDiag();
        renderSingleScenario();
        renderMultiShock();
        renderHeatmap();
        bindTips();
      }}

      document.getElementById("btn-scope-toggle").addEventListener("click", function () {{
        if (!picked.length) {{ alert("Vui lòng chọn ít nhất 1 cổ phiếu trong danh mục của bạn trước."); return; }}
        onlyPortfolio = !onlyPortfolio;
        renderAll();
      }});
      document.getElementById("pick-search").addEventListener("input", renderChipPicker);
      document.getElementById("filter-text").addEventListener("input", function () {{ renderSingleScenario(); renderMultiShock(); renderHeatmap(); bindTips(); }});
      document.getElementById("filter-sector").addEventListener("change", function () {{ renderSingleScenario(); renderMultiShock(); renderHeatmap(); bindTips(); }});
      document.querySelectorAll("#sc-buttons .sc-btn").forEach(function (b) {{
        b.addEventListener("click", function () {{
          activeSc = b.getAttribute("data-sc");
          try {{ history.replaceState(null, "", "#" + activeSc); }} catch (e) {{}}
          renderSingleScenario();
          bindTips();
        }});
      }});
      document.querySelectorAll(".tab-btn").forEach(function (b) {{
        b.addEventListener("click", function () {{
          document.querySelectorAll(".tab-btn").forEach(function (x) {{ x.classList.remove("active"); }});
          document.querySelectorAll(".tab-pane").forEach(function (x) {{ x.classList.remove("active"); }});
          b.classList.add("active");
          document.getElementById(b.getAttribute("data-tab")).classList.add("active");
        }});
      }});
      document.getElementById("btn-theme").addEventListener("click", function () {{
        var isDark = document.documentElement.classList.toggle("dark");
        try {{ localStorage.setItem("tvcp_theme", isDark ? "dark" : "light"); }} catch (e) {{}}
        renderPortfolioDiag();
        renderSingleScenario();
        renderMultiShock();
        bindTips();
      }});

      renderComboControls();
      renderAll();
    }})();
  </script>
  <a id="hub-back-link" href="../index.html" style="position:fixed;bottom:16px;left:16px;z-index:999;padding:8px 14px;border-radius:999px;background:#0f172a;color:#f8fafc;border:1px solid #334155;font:600 12.5px/1 system-ui,sans-serif;text-decoration:none;box-shadow:0 4px 12px rgba(0,0,0,0.22);">&lt;- Thu vien Co phieu</a>
  <!-- CHATBOT_WIDGET_START -->
  <link rel="stylesheet" href="../assets/chatbot.css?v=1" />
  <script src="../assets/chatbot.js?v=1" data-root=".." data-slug="" defer></script>
  <!-- CHATBOT_WIDGET_END -->
</body>
</html>"""

    MACRO_HTML_OUT.write_text(html_doc.replace("\u2014", "-").replace("\u2013", "-"), encoding="utf-8")
    print(f"MACRO_BUILT scenarios={len(SCENARIOS)} stocks={len(items)} html_kb={len(html_doc)/1024:.1f}")


if __name__ == "__main__":
    main()
