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
        "summary": "Lãi suất điều hành neo cao hoặc tăng thêm 50-100 bps đẩy WACC tăng, nén bội số P/E cổ phiếu tăng trưởng chưa có dòng tiền và tăng chi phí lãi vay nhóm đòn bẩy cao; đồng thời mở rộng biên lãi ròng (NIM) ở các ngân hàng Mỹ giàu CASA chi phí thấp, lợi suất danh mục dự trữ (float/USDC) và thưởng cho doanh nghiệp tiền mặt ròng khổng lồ.",
        "dalio_lens": "Trong máy kinh tế Ray Dalio, thắt chặt tiền tệ chuyển thu nhập từ con nợ/tài sản kỳ hạn dài sang chủ nợ tiền mặt và ngân hàng nắm CASA giá rẻ - NHƯNG chỉ tới ngưỡng trước khi đường cong đảo ngược hoặc nợ xấu bùng phát.",
        "analysis": {
            "transmission": [
                "1. Kênh chính sách & đường cong lợi suất: Fed nâng lãi ngắn hạn (SOFR/Fed Funds) nhưng lợi suất trái phiếu dài hạn 10Y quyết định chi phí chiết khấu WACC và áp lực lỗ sổ sách (HTM/AFS) trên danh mục trái phiếu ngân hàng.",
                "2. Kênh bảng cân đối & deposit beta: Tài sản cho vay thả nổi định giá lại nhanh, nhưng khách hàng tổ chức và cá nhân chuyển dần tiền gửi không lãi suất sang MMF/tiền gửi kỳ hạn (deposit beta tăng), ăn mòn dần lợi thế NIM nếu lãi neo cao quá lâu.",
                "3. Kênh P&L & định giá bội số: Ngân hàng giàu CASA Mỹ và nhà phát hành float/stablecoin hưởng lợi trực tiếp trước; ngược lại doanh nghiệp đòn bẩy cao (hàng không, BNPL, CapEx nặng) và cổ phiếu kỳ hạn dài (high-P/E, lỗ ròng) bị nén định giá.",
            ],
            "regional_split": [
                {
                    "region": "Ngân hàng Mỹ (US: JPM, BAC, WFC, C, NTRS)",
                    "verdict": "Phân hóa mạnh: Tốt cho JPM/NTRS, 2 mặt với BAC/WFC, Trung tính với C",
                    "detail": "Ngân hàng Mỹ hưởng lợi NIM nhờ tài sản cho vay định giá theo SOFR/Prime trong khi CASA chi phí thấp (JPM $655B CASA, NTRS lưu ký tổ chức). Tuy nhiên: (a) chỉ có lợi khi đường cong lợi suất dốc bình thường và nợ xấu chưa vỡ; (b) BAC vướng danh mục trái phiếu dài hạn HTM/AFS khổng lồ chịu lỗ sổ sách khi lợi suất tăng; (c) WFC chịu áp lực deposit beta và CRE văn phòng; (d) C cân bằng 2 chiều vì lợi thế Services/TTS bị triệt tiêu bởi nợ xấu thẻ tín dụng (NCO) và IB trầm lắng.",
                },
                {
                    "region": "Ngân hàng Châu Âu & Bắc Âu (EU/Nordic: DBKGn, NDASE, SEBa, SHBa, SWEDa, DANSKE)",
                    "verdict": "KHÔNG hưởng lợi trực tiếp từ Fed - chịu áp lực thả nổi & CRE",
                    "detail": "Fed KHÔNG quyết định lãi suất cho vay EUR/SEK/DKK (thuộc quyền ECB, Riksbank, Danmarks Nationalbank). Truyền dẫn chỉ gián tiếp: (1) chênh lệch lãi USD giữ EUR/SEK yếu, buộc ECB/Riksbank chậm hạ lãi hơn; (2) chi phí huy động bán buôn USD (USD funding/FX swap) đắt hơn với DBKGn/SEBa/NDASE; (3) khác với Mỹ (vay mua nhà khóa lãi cố định 30 năm), Thụy Điển/Bắc Âu (SHBa, SWEDa) dùng vay thế chấp & BĐS thương mại (CRE) kỳ hạn ngắn 3 tháng - 3 năm thả nổi, nên lãi neo cao nhanh chóng biến lợi NIM thành rủi ro nợ xấu CRE. Riêng DANSKE có mô hình Realkredit pass-through nên ít nhạy NIM trực tiếp.",
                },
                {
                    "region": "Phi tài chính & Fintech (Tiền mặt ròng vs. Đòn bẩy nợ)",
                    "verdict": "Thưởng cho Tiền mặt/Float (CRCL, OSCR, NVDA) - Phạt Nợ/BNPL (KLAR, AAL, AMZN)",
                    "detail": "Doanh nghiệp nắm tiền mặt ròng lớn (NVDA, GOOG) hoặc thu lãi trên float/dự trữ (CRCL $74B USDC, OSCR, UNH) có thêm lá chắn thu nhập tài chính. Ngược lại, doanh nghiệp vay nợ cao/FCF âm do CapEx hoặc chu kỳ (AAL $37,2B nợ, AMZN CapEx ~$220B, MTRS, KLAR) chịu kép cả chi phí lãi vay lẫn WACC chiết khấu tăng.",
                },
            ],
            "counter_thesis": [
                "Bẫy 'Ngân hàng luôn thắng khi Fed tăng lãi': Nếu tăng lãi gây đường cong đảo ngược kéo dài, ngân hàng phải trả lãi tiền gửi cao hơn lợi suất tài sản cũ hoặc kẹt lỗ HTM như SVB/BAC 2023.",
                "Đánh đồng cấu trúc vay Mỹ với Bắc Âu: Hộ gia đình Mỹ khóa lãi cố định 30 năm nên ít nhạy ngay với Fed, còn doanh nghiệp CRE và hộ gia đình Thụy Điển (SHBa/SWEDa) gánh lãi thả nổi chịu sốc dòng tiền cực nhanh.",
                "Bỏ qua độ trễ nợ xấu (Credit Lag): NIM mở rộng thấy ngay trong quý hiện tại, nhưng trích lập dự phòng thẻ tín dụng/CRE đến sau 4-6 quý và có thể xóa sạch phần NII tăng thêm.",
            ],
            "watch_indicators": [
                "Chênh lệch đường cong lợi suất US 10Y-2Y & tiền gửi không kỳ hạn (CASA / Deposit Beta)",
                "Lỗ chưa thực hiện HTM/AFS (AOCI) tại BAC, WFC, JPM",
                "Chênh lệch lãi suất Fed - ECB - Riksbank & chi phí FX Swap EUR/USD",
                "Tỷ lệ nợ quá hạn thẻ tín dụng (NCO) tại Mỹ và hệ số ICR/NPL nhóm CRE Thụy Điển (SHBa, SWEDa)",
            ],
        },
    },
    {
        "id": "fed_cut",
        "short": "Fed Hạ Lãi suất",
        "title": "Fed Hạ Lãi suất & Nới lỏng Tín dụng",
        "badge": "Nới lỏng Tiền tệ",
        "summary": "Chu kỳ cắt giảm lãi suất hạ chi phí vốn (WACC), kích hoạt tái cấp vốn nợ rẻ, phục hồi cầu mua nhà/ô tô trả góp, du lịch và đẩy giá vàng/kim loại quý; ngược lại bào mòn trực tiếp thu nhập lãi dự trữ của sàn/môi giới giữ tiền mặt (CRCL, NTRS) và nén NIM ngân hàng - nhưng hiệu quả thực tế phụ thuộc rất lớn vào việc Fed hạ lãi vì 'Hạ cánh mềm' hay 'Suy thoái khẩn cấp'.",
        "dalio_lens": "Hạ lãi suất kích thích đòn bẩy tín dụng mới, kéo dòng tiền rời khỏi tài sản tiền mặt sang cổ phiếu tăng trưởng dài hạn và hàng hóa thực - nhưng nếu hạ lãi vì kinh tế gãy, hiệu ứng sụt tín dụng thắng hiệu ứng WACC.",
        "analysis": {
            "transmission": [
                "1. Kênh WACC & tái cấp vốn: Lãi suất ngắn hạn giảm hạ chi phí vay mới và giảm chiết khấu dòng tiền tương lai cho cổ phiếu tăng trưởng (AI, phần mềm, điện mặt trời) và doanh nghiệp đòn bẩy nợ.",
                "2. Kênh bảng cân đối ngân hàng & tín dụng: Asset yield thả nổi giảm ngay trong khi tiền gửi kỳ hạn cần vài quý mới hạ lãi theo, ép NIM ngắn hạn; nhưng đồng thời giải tỏa lỗ sổ sách trái phiếu (HTM) và kích hoạt tái cấp vốn nhà ở/IB/M&A.",
                "3. Kênh sức mua & tài sản cứng: Lãi suất thế chấp và vay mua ô tô giảm kích cầu HD, TSLA, SOFI, KLAR; lãi suất thực giảm làm giảm chi phí cơ hội nắm giữ vàng (LUG, NEM, B).",
            ],
            "regional_split": [
                {
                    "region": "Ngân hàng & Fintech Mỹ (JPM, NTRS, BAC, C vs. SOFI, KLAR)",
                    "verdict": "NTRS/JPM/CRCL bị nén NII - BAC/C cân bằng hơn - SOFI/KLAR hưởng lợi rõ",
                    "detail": "JPM và đặc biệt NTRS cùng CRCL mất trực tiếp thu nhập lãi từ tiền gửi thanh khoản/dự trữ USDC. BAC lại cân bằng (0) vì phần NII giảm được bù bởi việc xóa bớt lỗ sổ sách HTM và phục hồi cho vay; C hưởng lợi (+1) từ phục hồi IB/M&A và giảm áp lực nợ xấu thẻ. Fintech cho vay (SOFI, KLAR) giảm chi phí vốn huy động và mở khóa tái cấp vốn vay sinh viên/thế chấp.",
                },
                {
                    "region": "Ngân hàng Châu Âu & Bắc Âu (SHBa, SWEDa, SEBa, NDASE, DBKGn, DANSKE)",
                    "verdict": "NIM thả nổi co hẹp nhanh nhưng nhẹ gánh CRE Thụy Điển",
                    "detail": "Khi Riksbank và ECB cắt lãi đồng pha hoặc theo sau Fed, các ngân hàng Bắc Âu (SHBa, SWEDa) bị co NIM rất nhanh vì tài sản cho vay kỳ hạn ngắn định giá lại tức thì. Đổi lại, khách hàng CRE và hộ gia đình vay thả nổi Thụy Điển được giải cứu chi phí trả nợ, giảm mạnh xác suất vỡ nợ hệ thống.",
                },
                {
                    "region": "Vàng, Hàng hóa & Bán lẻ/Nhà ở (LUG, NEM, HD, TSLA)",
                    "verdict": "Hưởng lợi kép trong kịch bản Hạ cánh mềm",
                    "detail": "Hạ lãi suất thực đẩy giá vàng và đồng (LUG, NEM, LUMI, FCX), trong khi lãi suất thế chấp Mỹ hạ nhiệt mở khóa nhu cầu sửa chữa/mua nhà dồn nén nhiều năm (HD, NUE).",
                },
            ],
            "counter_thesis": [
                "Phân biệt 'Maintenance Cut' vs 'Recession Cut': Trong lịch sử, nếu Fed hạ lãi khẩn cấp do thất nghiệp tăng vọt, cổ phiếu chu kỳ, ngân hàng và bán lẻ vẫn giảm mạnh bất chấp WACC thấp.",
                "Ngân hàng không phải khối đồng nhất khi lãi giảm: BAC bớt kẹt lỗ trái phiếu và IB của C/JPM hồi phục có thể bù đáng kể phần NIM thu hẹp.",
                "Lạm phát quay lại sau hạ lãi: Nếu lợi suất 10Y bật tăng ngược dù Fed cắt lãi ngắn hạn (bear steepening), cổ phiếu tăng trưởng P/E cao và HD sẽ không hưởng lợi như kỳ vọng.",
            ],
            "watch_indicators": [
                "Lợi suất trái phiếu Mỹ 10Y & lãi suất thế chấp cố định 30 năm (mục tiêu dưới 6%)",
                "Hoạt động phát hành cổ phiếu/M&A toàn cầu (IB Fee Pool)",
                "Tốc độ tăng trưởng danh mục cho vay tái cấp vốn tại SOFI, KLAR",
                "Độ dốc chênh lệch NIM và hướng dẫn NII cả năm của JPM, BAC, SEBa, SHBa",
            ],
        },
    },
    {
        "id": "trade_war_tariffs",
        "short": "Thuế quan & Cấm vận Chip",
        "title": "Chiến tranh Thương mại, Thuế quan (IEEPA/232) & Đạo luật S. 6088 (Cấm vận Chip 2026)",
        "badge": "Thương mại & Cấm vận Bán dẫn",
        "summary": "Tháng 12/2026 đánh dấu bước ngoặt cấm vận bán dẫn: Quốc hội Mỹ thông qua đạo luật lưỡng đảng Export Controls Modernization Act of 2026 (S. 6088, Hạ viện 331-0 ngày 21/12/2026) gộp AI OVERWATCH, MATCH Act, RASA, Chip Security và BLADE Act vào luật liên bang (phạt gấp 4x, thời hiệu 10 năm), trong khi Trung Quốc chỉ gia hạn tạm dừng lệnh cấm xuất khẩu khoáng sản (gallium, germanium, antimon, graphite) sang Mỹ đến 27/01/2027 và cảnh báo trả đũa.",
        "dalio_lens": "Chiến tranh thương mại biến hiệu quả toàn cầu hóa thành chủ quyền công nghệ và chuỗi cung ứng nội địa: biên lợi nhuận dịch chuyển từ nhà bán thiết bị/chip bị siết sang nhà sản xuất nội địa Mỹ và vật liệu chiến lược.",
        "analysis": {
            "transmission": [
                "1. Kênh luật hóa cấm vận chip & cloud (S. 6088 - 20-21/12/2026): AI OVERWATCH khóa giấy phép bắt buộc cho GPU/AI accelerator tiên tiến tới Trung Quốc/HK/Macau (bỏ miễn trừ chung); RASA đóng kẽ hở thuê compute đám mây nước ngoài (quy định trong 60 ngày); Chip Security bắt buộc định vị/kiểm tra phần cứng chống buôn lậu (1 năm); BLADE Act xử phạt đánh cắp mô hình AI, tăng mức phạt dân sự gấp 4x.",
                "2. Kênh thiết bị sản xuất & dịch vụ hậu mãi (MATCH Act): Siết xuất khẩu máy quang khắc DUV immersion, khắc/lắng đọng tiên tiến VÀ cả dịch vụ bảo trì, phụ tùng, cập nhật phần mềm tại các fab Trung Quốc bị hạn chế (SMIC, CXMT, YMTC). Đặt hạn chót 150 ngày cho đồng minh (Hà Lan/ASML, Nhật/TEL, EU) đồng bộ trước khi Mỹ áp hạn chế đơn phương/thứ cấp.",
                "3. Kênh thuế quan & trả đũa khoáng sản Trung Quốc (hạn 27/01/2027): Thuế IEEPA/232 làm đội giá vốn phần cứng/lắp ráp Á-Mỹ, trong khi MOFCOM chỉ gia hạn tạm dừng lệnh cấm Ga/Ge/Sb/graphite sang Mỹ từ 28/11/2026 đến 27/01/2027 và đe dọa trả đũa sau khi S. 6088 thông qua - tạo cú hích khổng lồ cho UAMY, MP, FSLR, NUE.",
            ],
            "regional_split": [
                {
                    "region": "Doanh nghiệp Nội địa & Bảo hộ Mỹ (UAMY, MP, FSLR, NUE, INTC vs. AAPL, QCOM)",
                    "verdict": "Phân cực cực đại: Thắng lớn ở khoáng sản/đúc chip Mỹ - Thiệt nặng ở lắp ráp Á/OEM TQ",
                    "detail": "UAMY, MP hưởng lợi trực tiếp từ mốc hết hạn tạm dừng khoáng sản Trung Quốc 27/01/2027; INTC được củng cố lý do chiến lược cho Intel Foundry 18A/14A dưới S. 6088; FSLR và NUE được bảo hộ thuế AD/CVD/232. Ngược lại AAPL, QCOM và AMZN bán lẻ gánh rủi ro thuế quan và trả đũa thị phần tại Trung Quốc.",
                },
                {
                    "region": "Nhóm Thiết bị WFE & Đồng minh EU/Nhật (LRCX, AMAT, ASML, TEL)",
                    "verdict": "Chịu sức ép trực diện từ MATCH Act (cả máy mới lẫn bảo trì CSBG/AGS)",
                    "detail": "Điều khoản MATCH Act trong S. 6088 đánh thẳng vào nguồn thu định kỳ (bảo trì, phụ tùng, phần mềm) và tạo căng thẳng ngoại giao Mỹ-EU-Hà Lan-Nhật vì hạn chót đồng bộ 150 ngày. Các doanh nghiệp công nghiệp Bắc Âu khác (VOLVb, AIR) chịu thuế xuất khẩu gián tiếp còn ngân hàng Bắc Âu (SHBa, SEBa, NDASE) gần như miễn nhiễm trực tiếp.",
                },
                {
                    "region": "AI Chips, Foundries, Memory & Cloud RASA (NVDA, AMD, AVGO, TSM, SKHY, MU, MSFT, AMZN, GOOG, ORCL, CRWV, NBIS)",
                    "verdict": "Rủi ro tuân thủ đa tầng: Cấm phần cứng trực tiếp + Kiểm soát cloud từ xa 60 ngày",
                    "detail": "NVDA/AMD chịu lệnh cấm luật hóa AI OVERWATCH và chi phí kiểm toán định vị Chip Security (1 năm) tại ĐNÁ/Trung Đông/Brazil. TSM/SKHY đối mặt kiểm tra truy xuất wafer-đến-gói chip và rủi ro giấy phép nhà máy Wuxi (BIS VEU). Nhóm Cloud/Neocloud (MSFT, AMZN, GOOG, ORCL, CRWV, NBIS) lần đầu chịu điều tiết trực tiếp từ RASA khi cho khách hàng hạn chế thuê GPU AI ở nước ngoài.",
                },
            ],
            "counter_thesis": [
                "Phản ứng từ đồng minh và Tổng thống Mỹ: Tổng thống Trump chỉ trích S. 6088 có thể châm ngòi thương chiến và từ chối ký (dù luật tiến tới hiệu lực không cần chữ ký), trong khi Hà Lan/EU/Nhật phản đối tính ngoài lãnh thổ và ASML vận động miễn trừ bảo trì.",
                "Độ trễ thay thế nội địa & biên độ giá: Các hãng TQ (AMEC/NAURA ~12,4% dry etch toàn cầu 2025) cần thêm 3-5 năm ở node tới hạn, còn nhu cầu AI/HBM phương Tây vẫn có thể bù phần nào công suất bị hụt tại TQ.",
                "Gia hạn đàm phán khoáng sản đột ngột: Nếu Bắc Kinh tiếp tục gia hạn tạm dừng sau 27/01/2027 (như đã làm ngày 24/11/2026), nhóm cổ phiếu khoáng sản nội địa (UAMY, MP) có thể rung lắc ngắn hạn.",
            ],
            "watch_indicators": [
                "Mốc hết hạn tạm dừng lệnh cấm gallium/germanium/antimon/graphite của MOFCOM Trung Quốc ngày 27/01/2027",
                "Quy định thực thi RASA (trong 60 ngày) đối với dịch vụ cloud/remote access của MSFT, AMZN, GOOG, ORCL, CRWV, NBIS",
                "Hạn chót 150 ngày của MATCH Act buộc Hà Lan (ASML), Nhật (TEL) và EU đồng bộ kiểm soát thiết bị & dịch vụ bảo trì",
                "Chuẩn định vị/chống buôn lậu Chip Security Act (1 năm) và mức phạt dân sự mới gấp 4x (thời hiệu 10 năm)",
            ],
        },
    },
    {
        "id": "us_elections_policy",
        "short": "Bầu cử & Chính sách Mỹ",
        "title": "Bầu cử Quốc hội Mỹ & Rủi ro Chính sách (ACA, Thuế, Chống Độc quyền)",
        "badge": "Chính sách & Pháp lý Mỹ",
        "summary": "Thay đổi thế cân bằng Quốc hội và chính quyền Mỹ tác động trực diện tới gia hạn trợ cấp ACA, khung thanh toán Medicare Advantage, đàm phán giá thuốc IRA, các vụ kiện chống độc quyền DOJ/FTC, khung pháp lý Stablecoin GENIUS Act và ngân sách quốc phòng/năng lượng.",
        "dalio_lens": "Khi xung đột chính trị phân cực gia tăng, rủi ro pháp lý, thuế doanh nghiệp và điều tiết độc quyền trở thành biến số định giá ngang hàng với chu kỳ kinh tế.",
        "analysis": {
            "transmission": [
                "1. Kênh ngân sách & trợ cấp công: Quốc hội nắm quyền gia hạn hay cắt trợ cấp ACA 2027 (OSCR, CNC), ưu đãi năng lượng sạch IRA/45X (FSLR, GEV Wind), ngân sách quốc phòng và đầu tư lưới điện/hạ tầng.",
                "2. Kênh cơ quan hành pháp & giám sát (CMS, DOJ, FTC, SEC): Chính quyền điều chỉnh đơn giá Medicare Advantage V28 (UNH, HUM, ELV), danh sách ép giá thuốc IRA (LLY, NVO, ABBV, PFE), chống độc quyền Big Tech (GOOG, AAPL, AMZN, META) và nới lỏng vốn ngân hàng (Basel III Endgame) hay cấp phép Crypto (CRCL, COIN).",
                "3. Kênh thuế TNDN & chính sách đối ngoại: Thuế doanh nghiệp Mỹ (21% vs 28%) ảnh hưởng trực tiếp EPS các mã thu nhập nội địa cao, trong khi áp lực chia sẻ gánh nặng NATO ép Châu Âu tự chủ vũ khí.",
            ],
            "regional_split": [
                {
                    "region": "Y tế, Ngân hàng & Big Tech Mỹ",
                    "verdict": "Rủi ro cao ở Bảo hiểm ACA/Medicare & Big Tech - Thuận lợi ở Ngân hàng G-SIB & Fintech Crypto",
                    "detail": "OSCR, CNC, HUM đối diện biến động nhị phân theo chính sách Quốc hội về ACA và Medicare Advantage; GOOG, AAPL đối mặt kiện DOJ. Ngược lại JPM, WFC, BAC hưởng lợi nếu nới quy chuẩn vốn/M&A và CRCL/COIN/HOOD bứt phá dưới hành lang pháp lý tài sản số.",
                },
                {
                    "region": "Châu Âu & Bắc Âu (Quốc phòng vs. Dược phẩm xuất Mỹ)",
                    "verdict": "Tách đôi rõ rệt: Vũ khí EU tăng tốc - Dược EU (NVO, AZN) chịu sức ép giá thuốc Mỹ",
                    "detail": "Áp lực từ Washington về tự chủ quốc phòng đẩy đơn hàng dài hạn cho SAAB, RHMG, KOG, LDOF, HAGG, TCFP. Trong khi đó NVO và AZN có >45%-55% doanh thu từ Mỹ nên vẫn nhạy trực tiếp với cơ chế ép giá thuốc IRA và thuế quan dược phẩm Mỹ.",
                },
            ],
            "counter_thesis": [
                "Quốc hội chia rẽ (Gridlock) thường được thị trường chứng khoán ưa thích vì khóa chặt các dự luật tăng thuế hay cải cách cực đoan bất ngờ.",
                "Rủi ro phân tách Big Tech của DOJ thường kéo dài nhiều năm qua các cấp kháng cáo, và đôi khi giá trị tổng các mảnh (SOTP) của GOOG/AMZN còn cao hơn khi hợp nhất.",
                "Các bang Đỏ vẫn hưởng phần lớn việc làm nhà máy từ đạo luật IRA/CHIPS nên việc bãi bỏ hoàn toàn 45X/CHIPS khó đạt đồng thuận lưỡng viện.",
            ],
            "watch_indicators": [
                "Dự luật gia hạn trợ cấp phí bảo hiểm ACA (ePTC) trước kỳ chốt 2027",
                "Thông báo tỷ lệ thanh toán CMS Advance/Final Notice cho Medicare Advantage & danh mục thuốc IRA",
                "Phán quyết khắc phục độc quyền DOJ (GOOG Search/AdTech, AAPL) và lộ trình Basel III Endgame",
                "Hướng dẫn thực thi GENIUS Act (Stablecoin) và dự luật cấu trúc thị trường tài sản số",
            ],
        },
    },
    {
        "id": "inflation_oil_shock",
        "short": "Lạm phát & Giá Dầu",
        "title": "Lạm phát Neo Cao & Cú sốc Giá Dầu / Hàng hóa ($100+/bbl)",
        "badge": "Lạm phát & Hàng hóa",
        "summary": "Giá dầu thô, khí đốt và cước vận tải vọt lên khiến chi phí nhiên liệu và đầu vào ăn mòn biên lợi nhuận hãng hàng không, ô tô, bán lẻ truyền thống; nhưng giúp các hãng dầu khí thượng nguồn, mỏ vàng/đồng, mạng thanh toán thu phí % danh nghĩa (Visa/Mastercard) và bán lẻ quy mô giữ giá bứt phá.",
        "dalio_lens": "Lạm phát hàng hóa làm suy giảm sức mua tiền pháp định, ưu ái tài sản cứng (năng lượng, kim loại) và doanh nghiệp có quyền chuyển giá tức thời.",
        "analysis": {
            "transmission": [
                "1. Kênh chi phí đầu vào & nhiên liệu trực diện: Dầu thô >$100-$130/bbl và nhiên liệu bay (jet fuel) lập tức bóp nghẹt biên lợi nhuận hãng hàng không (AAL, DAL, UAL, NAS) và cước logistics toàn cầu.",
                "2. Kênh chuyển giá & thu phí danh nghĩa: Doanh nghiệp thượng nguồn dầu khí/kim loại (XOM, CVX, EQNR, SHELI, NEM, LUG) ghi nhận đòn bẩy FCF cực lớn; mạng thanh toán V/MA/AXP hưởng phí % trên tổng giá trị hóa đơn tăng danh nghĩa.",
                "3. Kênh hiệu ứng thứ cấp lên lãi suất: Cú sốc dầu kéo lạm phát CPI toàn phần tăng trở lại, trói tay Fed/ECB không thể hạ lãi suất, gián tiếp trừng phạt nhóm P/E cao và nợ lớn.",
            ],
            "regional_split": [
                {
                    "region": "Mỹ vs. Châu Âu/Bắc Âu (Năng lượng & Hàng không)",
                    "verdict": "Na Uy/Năng lượng Bắc Mỹ thắng lớn - Hàng không ít phòng hộ thiệt nặng nhất",
                    "detail": "EQNR, AKRBP, SHELI tại Châu Âu và XOM, CVX, COP, CNQ tại Bắc Mỹ hưởng lợi trực tiếp từ giá dầu/khí đốt cao (đặc biệt EQNR với khí đốt ống Châu Âu). Trong ngành hàng không, RYAAY phòng hộ ~80% nhiên liệu ở giá thấp nên chịu đòn nhẹ hơn và chiếm thị phần từ các hãng Mỹ ít hedge như AAL.",
                },
                {
                    "region": "Bán lẻ & Tiêu dùng (Quyền định giá vs. Co bóp chi tiêu)",
                    "verdict": "Kho sỉ/Siêu thị (COST, WMT, AXFO) vượt trội thời trang/du lịch (LULU, RCL)",
                    "detail": "Người tiêu dùng thắt chặt chi tiêu không thiết yếu (du thuyền RCL, thời trang LULU/ANF) và đổ dồn về đại siêu thị giá trị COST, WMT (Mỹ) và AXFO (Thụy Điển) nhờ tỷ trọng thực phẩm thiết yếu cao và khả năng giữ giá.",
                },
            ],
            "counter_thesis": [
                "Giá dầu vọt quá cao ($120-$140+/bbl) sẽ tự kích hoạt 'phá hủy cầu' (demand destruction) và suy thoái kinh tế, kéo giá dầu và cổ phiếu năng lượng sụp đổ theo sau.",
                "Thuế lợi nhuận bất thường (Windfall Profit Tax) tại Anh/EU (ảnh hưởng SHELI, EQNR, AKRBP) có thể cắt bớt phần siêu lợi nhuận của thượng nguồn.",
                "Phòng hộ nhiên liệu (fuel hedging) tạo sự phân hóa lớn trong ngắn hạn: hãng đã khóa giá dầu thấp như RYAAY thậm chí tăng thị phần tương đối trong 2-3 quý đầu cú sốc.",
            ],
            "watch_indicators": [
                "Giá dầu Brent/WTI, giá khí đốt TTF Châu Âu và crack spread lọc dầu/jet fuel",
                "Tỷ lệ phòng hộ nhiên liệu (fuel hedge ratio) hàng quý của RYAAY, DAL, UAL, AAL",
                "Kỳ vọng lạm phát 5Y5Y & CPI lõi Mỹ/Eurozone quyết định phản ứng của Fed/ECB",
                "Same-store sales (SSSG) mảng tạp hóa của COST, WMT, AXFO so với nhóm tùy ý (RCL, ANF)",
            ],
        },
    },
    {
        "id": "geopolitics_nato",
        "short": "Địa chính trị & NATO",
        "title": "Căng thẳng Địa chính trị & Tái vũ trang NATO (2%-3,5% GDP)",
        "badge": "Quốc phòng & An ninh",
        "summary": "Xung đột kéo dài tại Đông Âu/Trung Đông và áp lực tăng ngân sách quốc phòng châu Âu-Mỹ bơm backlog kỷ lục nhiều năm cho nhà thầu vũ khí, radar, tên lửa, khí đốt Na Uy và khoáng sản chiến lược; nhưng đe dọa rủi ro đóng không phận, eo biển Đài Loan và chuỗi sản xuất bán dẫn.",
        "dalio_lens": "Trật tự thế giới chuyển từ hợp tác đa phương sang cạnh tranh chiến lược: chi tiêu quốc phòng trở thành khoản chi bắt buộc phi chu kỳ của các quốc gia.",
        "analysis": {
            "transmission": [
                "1. Kênh ngân sách quốc phòng đa năm: Các thành viên NATO nâng chi tiêu lên 2,5%-3,5% GDP tạo đơn hàng kéo dài 5-10 năm cho đạn dược, phòng không, chiến hạm, cảm biến và AI chiến trường.",
                "2. Kênh đứt gãy chuỗi cung ứng & tuyến vận tải: Nguy cơ leo thang tại eo biển Đài Loan, Biển Đỏ hoặc Đông Âu trực tiếp đe dọa công suất đúc chip tiên tiến (TSM) và đóng cửa đường bay quốc tế.",
                "3. Kênh an ninh năng lượng & tài nguyên: Châu Âu duy trì nhu cầu khí đốt ngoài Nga (EQNR) và phương Tây phải mua đất hiếm, antimon ngoài Trung Quốc bất kể giá vốn (MP, UAMY).",
            ],
            "regional_split": [
                {
                    "region": "Châu Âu/Bắc Âu (RHMG, SAAB, KOG, LDOF, TCFP, HAGG, RR) vs. Quốc phòng Mỹ (LMT, RTX, GD)",
                    "verdict": "Châu Âu tốc độ tăng backlog bùng nổ nhất - Mỹ giữ lợi thế quy mô công nghệ lõi",
                    "detail": "Do xuất phát điểm thiếu hụt kho đạn dược và thiết bị từ mức chi <1,5% GDP trước đây, tốc độ tăng trưởng đơn hàng của RHMG, SAAB, KOG, LDOF, HAGG đang vượt trội nhóm nhà thầu truyền thống Mỹ (LMT, GD, RTX) vốn vẫn giữ quy mô tuyệt đối khổng lồ và xuất khẩu FMS.",
                },
                {
                    "region": "Châu Á & Chuỗi Bán dẫn (TSM, SKHY, NVDA, AVGO, AAPL)",
                    "verdict": "Rủi ro tập trung địa lý cao nhất toàn thị trường",
                    "detail": "Phần lớn chip AI tiên tiến N3/N2 và đóng gói CoWoS toàn cầu phụ thuộc vào Đài Loan (TSM) và chuỗi bộ nhớ Hàn Quốc (SKHY), khiến mọi căng thẳng Đông Á ngay lập tức tạo mức chiết khấu rủi ro lên nhóm bán dẫn.",
                },
            ],
            "counter_thesis": [
                "Thỏa thuận ngừng bắn đột ngột tại Đông Âu hoặc Trung Đông có thể gây chốt lời mạnh ở nhóm cổ phiếu quốc phòng đang giao dịch ở bội số lịch sử cao (như RHMG, SAAB, KOG) dù chu kỳ bù đắp kho đạn vẫn kéo dài nhiều năm.",
                "Nút thắt năng lực sản xuất (thiếu thuốc nổ, nhân lực kỹ sư, linh kiện động cơ) khiến thời gian chuyển hóa backlog khổng lồ thành doanh thu và tiền mặt chậm hơn kỳ vọng.",
                "Ngân sách công phình to làm tăng thâm hụt tài khóa các nước EU/Mỹ, kéo lợi suất trái phiếu chính phủ tăng và giới hạn dư địa mở rộng P/E.",
            ],
            "watch_indicators": [
                "Tỷ lệ Book-to-Bill & tổng Order Backlog hàng quý của RHMG, SAAB, LMT, RTX, KOG",
                "Mục tiêu chi tiêu quốc phòng % GDP trong ngân sách thực tế của Đức, Thụy Điển, Ba Lan và Mỹ",
                "Tiến độ mở rộng nhà máy ngoài Đài Loan của TSM (Arizona, Kumamoto, Dresden)",
                "Giá khí đốt TTF Châu Âu và lưu lượng vận tải hàng hải qua Biển Đỏ/eo biển Hormuz",
            ],
        },
    },
    {
        "id": "ai_capex_slowdown",
        "short": "Chững CapEx AI",
        "title": "Đảo chiều Chu kỳ CapEx AI / Hyperscalers Tiêu hóa Công suất",
        "badge": "Phản đề Chu kỳ AI",
        "summary": "Kịch bản đảo ngược kiểu Charlie Munger: nếu các gã khổng lồ đám mây tạm dừng tốc độ đốt CapEx hàng trăm tỷ USD để đợi ROI phần mềm, nhóm GPU/HBM/thiết bị bán dẫn/tuabin điện trung tâm dữ liệu/Neocloud sẽ nén bội số mạnh; trong khi các công ty phần mềm hưởng chi phí suy luận rẻ và nhóm cổ phiếu phòng thủ thu hút dòng tiền quay lại.",
        "dalio_lens": "Mọi chu kỳ đầu tư hạ tầng lớn đều có pha tiêu hóa công suất: người bán xẻng chịu đòn bẩy hoạt động hai chiều khi đơn hàng chậm lại.",
        "analysis": {
            "transmission": [
                "1. Kênh cắt giảm/giãn tiến độ đơn hàng phần cứng: Chỉ cần tăng trưởng CapEx của 4 Hyperscalers (MSFT, GOOG, AMZN, META) giảm tốc từ +40%/năm về 0%-5%, đòn bẩy hoạt động khiến doanh thu/lợi nhuận nhóm GPU, HBM, thiết bị WFE và Neocloud đảo chiều mạnh.",
                "2. Kênh hạ tầng điện & làm mát Data Center: Nhóm hưởng lợi thứ cấp từ nút thắt điện và giải nhiệt AI (GEV, ENR1n, ABB, MTRS, ATCOb) đối mặt nguy cơ hủy hoặc lùi tiến độ đặt chỗ (reservations).",
                "3. Kênh xoay vòng dòng tiền & giảm chi phí suy luận: Hyperscalers bảo toàn được dòng tiền tự do (FCF), phần mềm ứng dụng có biên gộp tốt hơn nhờ giá token/suy luận rẻ, và dòng tiền tổ chức luân chuyển về Y tế, Bán lẻ, Tài chính phòng thủ.",
            ],
            "regional_split": [
                {
                    "region": "Bán dẫn & Neocloud Mỹ/Châu Á (NVDA, AVGO, MU, SKHY, TSM, CRWV, NBIS)",
                    "verdict": "Chịu lực nén định giá và rủi ro chu kỳ nặng nhất",
                    "detail": "Nhóm thuần phần cứng/bộ nhớ HBM (NVDA, MU, SKHY, AVGO, LRCX, AMAT) và Neocloud vay nợ đòn bẩy để mua GPU (CRWV, NBIS) nhạy cảm trực diện nhất nếu ROI AI chậm hóa đơn.",
                },
                {
                    "region": "Điện khí hóa Châu Âu (ENR1n, ABB, MTRS, ATCOb) vs. Hyperscalers Mỹ (AMZN, GOOG, MSFT)",
                    "verdict": "Hạ tầng điện EU/Thụy Điển chịu lùi đơn hàng - Big Tech Mỹ giảm áp lực đốt FCF",
                    "detail": "Các công ty công nghiệp Bắc Âu/Châu Âu đã được định giá lại (re-rate) nhờ câu chuyện Data Center (MTRS, ABB, ENR1n) chịu rủi ro co P/E; ngược lại chính các chủ đầu tư Mỹ (như AMZN đang FCF âm vì CapEx ~$220B) có thể được giải tỏa áp lực khấu hao.",
                },
            ],
            "counter_thesis": [
                "Cạnh tranh AI mang tính 'tù nhân tiến thoái lưỡng nan' (Prisoner's Dilemma): không Big Tech nào dám đơn phương ngừng đầu tư vì sợ thua cuộc đua nền tảng thế hệ mới.",
                "Khác với bọt đường cáp quang 2000 dùng nợ rác, phần lớn CapEx AI hiện tại được tài trợ từ dòng tiền tự do khổng lồ của MSFT, GOOG, META, AMZN.",
                "Hạ tầng lưới điện tại Châu Âu và Mỹ vẫn đang thiếu hụt cấu trúc tích lũy nhiều thập kỷ (GEV, ENR1n, ABB) do xe điện, tái công nghiệp và thay thế lưới cũ, không chỉ phụ thuộc riêng AI.",
            ],
            "watch_indicators": [
                "Kế hoạch CapEx quý & năm của bộ tứ MSFT, GOOG, AMZN, META và tỷ lệ CapEx/Doanh thu",
                "Độ dốc tồn kho & giá hợp đồng HBM3E/HBM4 tại SKHY và MU",
                "Tốc độ tăng trưởng doanh thu Cloud AI & phần mềm trả phí (ARR Copilot/Vertex/Bedrock/Claude) so với chi phí GPU",
                "Tỷ lệ sử dụng công suất & chi phí lãi vay của nhóm Neocloud (CRWV, NBIS, ORCL)",
            ],
        },
    },
    {
        "id": "credit_recession",
        "short": "Suy thoái & Tín dụng",
        "title": "Suy thoái Kinh tế & Thắt chặt Tín dụng (Credit Crunch / NPL Tăng)",
        "badge": "Suy thoái Vĩ mô",
        "summary": "Khi thất nghiệp tăng và tỷ lệ nợ xấu (NPL/charge-off) leo thang, ngân hàng cho vay dưới chuẩn, fintech BNPL, hàng không, du thuyền, thời trang và các công ty lỗ ròng gánh nợ cao sẽ bị ép bán/nén định giá nặng nề; ngược lại y tế thiết yếu, bán lẻ giá rẻ, vàng và quốc phòng phòng thủ vượt trội.",
        "dalio_lens": "Trong pha suy giảm tín dụng, bảng cân đối ít nợ, tiền mặt ròng dương và nhu cầu thiết yếu là lá chắn sống còn của Morgan Housel và Benjamin Graham.",
        "analysis": {
            "transmission": [
                "1. Kênh chất lượng tài sản & xóa nợ: Thất nghiệp tăng đẩy tỷ lệ quá hạn thẻ tín dụng, vay tín chấp, BNPL và BĐS thương mại (CRE) lên cao, buộc ngân hàng/fintech tăng trích lập dự phòng (provision).",
                "2. Kênh siết thanh khoản & tái cấp vốn: Chênh lệch trái phiếu lợi suất cao (High Yield Credit Spread) nới rộng khiến các công ty nợ lớn, dòng tiền âm hoặc xếp hạng dưới chuẩn đầu tư gặp khó khi đảo nợ.",
                "3. Kênh dịch chuyển tiêu dùng (Trade-down): Hộ gia đình cắt giảm du lịch, du thuyền, thời trang cao cấp, dồn chi tiêu vào thực phẩm giá trị, y tế bắt buộc và giữ tài sản trú ẩn.",
            ],
            "regional_split": [
                {
                    "region": "Tài chính Mỹ (JPM, NTRS vs. C, BAC, WFC, KLAR, SOFI)",
                    "verdict": "Phân hóa theo tệp khách hàng: Pháo đài vốn/Lưu ký vượt trội - Tín dụng tiêu dùng/BNPL chịu đòn",
                    "detail": "JPM (vốn dày, gom thị phần khủng hoảng) và NTRS (phí lưu ký ít rủi ro tín dụng) đứng vững tốt hơn nhiều so với fintech vay tiêu dùng/BNPL (KLAR, SOFI) hay ngân hàng phơi nhiễm cao thẻ tín dụng phổ thông (C).",
                },
                {
                    "region": "Ngân hàng & Tiêu dùng Châu Âu/Bắc Âu (SHBa, SWEDa, AXFO, APOTEA, RCL/LULU)",
                    "verdict": "CRE Bắc Âu nhạy suy thoái công nghiệp - Bán lẻ thiết yếu & Quốc phòng EU đứng vững",
                    "detail": "Tại Bắc Âu, suy thoái làm tăng rủi ro BĐS thương mại (SHBa) và công nghiệp xuất khẩu (VOLVb, SAND, SSABb), trong khi AXFO, APOTEA, LUG và khối quốc phòng (SAAB, RHMG, KOG) trở thành hầm trú ẩn dòng tiền.",
                },
            ],
            "counter_thesis": [
                "Chính phủ và NHTW hiện đại phản ứng kích thích tài khóa + tiền tệ rất nhanh khi suy thoái xảy ra, khiến đáy cổ phiếu chu kỳ thường tạo trước khi số liệu GDP/thất nghiệp tạo đáy.",
                "Những cổ phiếu phòng thủ chất lượng cao (COST, UNH, LLY, WMT) có thể đã giao dịch ở bội số quá đắt trước suy thoái, dẫn tới dư địa tăng hạn chế dù lợi nhuận ổn định.",
                "Ngân hàng đầu bảng như JPM thường dùng suy thoái để mua lại tài sản giá rẻ hoặc hút tiền gửi chạy trốn từ ngân hàng nhỏ, tạo nền tăng trưởng cho chu kỳ tiếp theo.",
            ],
            "watch_indicators": [
                "Chênh lệch tín dụng US High Yield OAS & tiêu chuẩn cho vay của các ngân hàng (SLOOS)",
                "Tỷ lệ thất nghiệp Mỹ/EU, số đơn xin trợ cấp thất nghiệp hàng tuần và tỷ lệ NCO thẻ tín dụng",
                "Trích lập dự phòng rủi ro tín dụng (Provision for Credit Losses) của JPM, C, BAC, KLAR, SHBa",
                "Đơn đặt hàng mới PMI sản xuất và lưu lượng giao nhận hàng hóa toàn cầu",
            ],
        },
    },
    {
        "id": "usd_surge",
        "short": "USD Tăng Mạnh",
        "title": "Đồng USD Tăng Mạnh (DXY Surge / Áp lực Tỷ giá Ngoại tệ)",
        "badge": "Tiền tệ & Tỷ giá FX",
        "summary": "Đồng USD tăng 8%-12% so với EUR/SEK/NOK/GBP/TWD/KRW bào mòn tăng trưởng báo cáo của các tập đoàn đa quốc gia Mỹ thu >45% doanh thu nước ngoài; nhưng lại mở rộng biên lợi nhuận quy đổi cho nhà xuất khẩu Bắc Âu/Châu Âu/Đài Loan/Hàn Quốc bán hàng bằng USD (dầu khí Na Uy, mỏ vàng, bán dẫn TSMC/SK hynix, công nghiệp Thụy Điển).",
        "dalio_lens": "Tỷ giá là van cân bằng giữa các nền kinh tế: đồng nội tệ yếu hỗ trợ nhà xuất khẩu thu USD trong khi siết biên độ quy đổi của đế chế đa quốc gia Mỹ.",
        "analysis": {
            "transmission": [
                "1. Kênh quy đổi báo cáo (Translation FX): Doanh thu ngoài nước Mỹ của tập đoàn Mỹ khi quy đổi về USD bị bốc hơi phần trăm tương ứng mức tăng của chỉ số DXY (AAPL, GOOG, MSFT, META, KO, PEP, PM/OREP quy đổi ngược).",
                "2. Kênh lợi thế chi phí nội tệ - doanh thu USD (Transaction Margin): Nhà xuất khẩu định giá bán bằng USD (dầu Brent, vàng, chip, máy móc công nghiệp) trong khi trả lương/thuế/điện bằng SEK, NOK, DKK, EUR, TWD, KRW hưởng mở rộng biên lợi nhuận ròng.",
                "3. Kênh nợ USD toàn cầu & ngân hàng: Đồng USD mạnh thắt chặt thanh khoản USD ngoài nước Mỹ, tăng chi phí FX swap cho ngân hàng Châu Âu vay USD nhưng lại giảm áp lực chi phí của doanh nghiệp Mỹ mua hàng nhập khẩu nếu không vướng thuế quan.",
            ],
            "regional_split": [
                {
                    "region": "Đa quốc gia Mỹ vs. Nội địa Mỹ (AAPL, GOOG, MSFT vs. WMT, OSCR, NUE, WFC)",
                    "verdict": "Đa quốc gia Mỹ gặp gió ngược FX - Doanh nghiệp thuần nội địa Mỹ miễn nhiễm",
                    "detail": "Tập đoàn Mỹ có >50% doanh thu quốc tế (AAPL, GOOG, KO, V, MA) chịu lực cản 2%-5% tăng trưởng doanh thu báo cáo; ngược lại doanh nghiệp thuần nội địa Mỹ (OSCR, UNH, WFC, NUE, FSLR) giữ nguyên dòng tiền USD.",
                },
                {
                    "region": "Châu Âu, Bắc Âu & Châu Á xuất khẩu (TSM, SKHY, LUG, SAND, SAAB, NVO, EQNR)",
                    "verdict": "Người thắng lớn từ tỷ giá USD mạnh (khi chưa tính thuế quan trả đũa)",
                    "detail": "TSM (TWD), SKHY (KRW), NVO (DKK), EQNR (NOK), SAAB/SAND/LUG (SEK) bán sản phẩm bằng USD nhưng hạch toán chi phí/lợi nhuận bằng nội tệ yếu, tạo cú hích biên gộp và cổ tức rất rõ cho nhà đầu tư.",
                },
            ],
            "counter_thesis": [
                "Hợp đồng phòng hộ tỷ giá (FX hedging) làm chậm hiệu ứng thực tế 2-4 quý và có thể tạo lỗ định giá lại phái sinh trên báo cáo tài chính ngắn hạn (ví dụ SAAB hoặc hàng không EU mua máy bay/nhiên liệu bằng USD).",
                "DXY tăng quá nóng thường kích thích NHTW Châu Á/Châu Âu can thiệp bán trái phiếu Mỹ hoặc thắt chặt tiền tệ phòng vệ, gây biến động thị trường tài sản rủi ro toàn cầu.",
                "Các hãng hàng không Châu Âu (RYAAY, LHAG, NAS) dù thu vé bằng EUR/SEK nhưng phải trả tiền thuê máy bay, phụ tùng và nhiên liệu định giá bằng USD nên thực chất chịu THIỆT khi USD tăng mạnh.",
            ],
            "watch_indicators": [
                "Chỉ số DXY và cặp tỷ giá EUR/USD, USD/SEK, USD/NOK, USD/TWD, USD/KRW",
                "Tác động quy đổi tỷ giá (FX headwind/tailwind bps) trong phần hướng dẫn quý của AAPL, GOOG, NVO, TSM",
                "Chi phí cơ sở tiền tệ chéo (Cross-currency basis swap EUR/USD) ảnh hưởng ngân hàng Châu Âu",
                "Chi phí nhiên liệu & thuê tàu bay USD của các hãng hàng không ngoài Mỹ (RYAAY, LHAG, NAS)",
            ],
        },
    },
    {
        "id": "crypto_policy",
        "short": "Crypto & Stablecoin",
        "title": "Chính sách Tài sản số, Stablecoin (GENIUS Act) & Chu kỳ Crypto",
        "badge": "Tài sản số & Fintech",
        "summary": "Khung pháp lý minh bạch (GENIUS Act, MiCA) kết hợp thanh khoản thị trường crypto hưng phấn bùng nổ khối lượng giao dịch, lưu hành USDC và lợi nhuận môi giới số; ngược lại mùa đông crypto hay siết quy định sẽ nén mạnh doanh thu phí giao dịch của sàn và thợ đào/hạ tầng blockchain.",
        "dalio_lens": "Tài sản số vận động như tài sản beta thanh khoản cao kết hợp xu hướng thay thế thanh toán xuyên biên giới truyền thống.",
        "analysis": {
            "transmission": [
                "1. Kênh khung pháp lý định chế: GENIUS Act (Mỹ) và MiCA (Châu Âu) cho phép ngân hàng/doanh nghiệp thanh toán tích hợp stablecoin (USDC) hợp pháp và mở đường cho sản phẩm lưu ký/phái sinh tổ chức.",
                "2. Kênh thanh khoản & vòng quay giao dịch (Volume Beta): Thị trường crypto tăng thu hút dòng tiền bán lẻ lẫn ETF tổ chức, nhân gấp đôi khối lượng giao dịch phí cao trên sàn (COIN, HOOD, ETOR) và nhu cầu lưu hành USDC (CRCL).",
                "3. Kênh cạnh tranh với hệ thống ngân hàng & thanh toán truyền thống: Nếu stablecoin thanh toán B2B/xuyên biên giới tăng tốc mạnh, biên phí ngoại hối/chuyển tiền truyền thống của ngân hàng và mạng thẻ có thể chịu áp lực dài hạn nếu không kịp tích hợp.",
            ],
            "regional_split": [
                {
                    "region": "Fintech & Hạ tầng Crypto Mỹ (CRCL, COIN, HOOD, ETOR, SOFI)",
                    "verdict": "Độ nhạy trực diện +2 đến +3 theo chu kỳ thanh khoản & hành lang SEC/Quốc hội",
                    "detail": "CRCL hưởng lợi cấu trúc khi USDC thành chuẩn stablecoin được liên bang bảo chứng (dù vẫn phụ thuộc lãi suất Fed cho phần Reserve Income), trong khi COIN và HOOD có beta cao nhất theo volume spot/derivatives và staking.",
                },
                {
                    "region": "Châu Âu & Thanh toán Toàn cầu (MiCA, V, MA, KLAR, DBKGn)",
                    "verdict": "Tác động chọn lọc: MiCA mở chuẩn EURC - V/MA tích hợp để phòng thủ",
                    "detail": "Tại Châu Âu, khung MiCA chuẩn hóa phát hành stablecoin (tạo dư địa EURC cho CRCL và dịch vụ lưu ký tổ chức tại một số ngân hàng EU), trong khi Visa/Mastercard tích cực làm lớp thanh toán bù trừ stablecoin để giữ vị thế mạng lưới.",
                },
            ],
            "counter_thesis": [
                "Mâu thuẫn tự nhiên giữa 2 động lực của CRCL: bùng nổ chu kỳ crypto tăng lượng lưu hành USDC, NHƯNG nếu Fed phải hạ lãi suất để bơm thanh khoản cho crypto thì biên thu nhập lãi trên dự trữ USDC lại bị ăn mòn.",
                "Nén phí giao dịch (Fee Compression): Khi ETF Bitcoin/Ether giao ngay và các sàn cạnh tranh phí về gần 0, doanh thu bán lẻ của COIN/HOOD/ETOR rất dễ sụt giảm trong mùa đông crypto.",
                "Nếu các ngân hàng G-SIB Mỹ (JPM Coin/tiền gửi token hóa) được cấp phép phát hành deposit token rộng rãi, lợi thế độc quyền hạ tầng thanh toán của stablecoin độc lập có thể bị thu hẹp.",
            ],
            "watch_indicators": [
                "Vốn hóa lưu hành USDC & chi phí chia sẻ doanh thu phân phối (ARC/Coinbase share) của CRCL",
                "Khối lượng giao dịch giao ngay/phái sinh bán lẻ & tỷ lệ phí ròng (Take Rate) tại COIN, HOOD, ETOR",
                "Tiến độ thực thi GENIUS Act (Mỹ), MiCA (EU) và quy định lưu ký ngân hàng (SAB 121/thay thế)",
                "Thanh khoản M2 toàn cầu và dòng vốn vào/ra các quỹ Spot Crypto ETF hàng tuần",
            ],
        },
    },
    {
        "id": "cuba_caribbean_crisis",
        "short": "Xung đột Cuba",
        "title": "Xung đột Mỹ - Cuba & Khủng hoảng Vùng Caribe (28/12/2026)",
        "badge": "Địa chính trị Caribe",
        "summary": "Ngày 28/12/2026 (~02:00 EST), tiêm kích F-35 Lightning II thuộc SOUTHCOM Mỹ thả 32 quả đạn dẫn đường chính xác vào cơ sở quân sự và xưởng tàu hải quân tại Cảng Havana - hành động quân sự trực diện nhất của Mỹ tại Cuba kể từ Vịnh Con Lợn 1961. Sự kiện nối tiếp lệnh phong tỏa nhiên liệu de facto năm 2026 (cắt nguồn dầu Venezuela & gây áp lực Pemex Mexico), khiến FAA tạm đóng không phận Cuba, AAL hủy hàng chục chuyến bay từ Miami, cổ phiếu du thuyền giảm 2%-3% và giá dầu nhích tăng theo phần bù rủi ro.",
        "dalio_lens": "Cú sốc địa chính trị cận biên Mỹ làm tăng ngay phần bù bảo hiểm vận tải, nhiên liệu và quốc phòng khu vực; nhưng phải tách biệt phản ứng tâm lý ngắn hạn (thị trường mỏng dịp nghỉ lễ) khỏi tác động cung dầu thực tế (~40.000 thùng/ngày).",
        "analysis": {
            "transmission": [
                "1. Kênh Hàng không & Du thuyền Caribe (Tác động trực tiếp nhất): FAA tạm đóng không phận thương mại Cuba buộc AAL hủy hàng chục chuyến từ hub Miami (DAL/UAL chịu áp lực theo), trong khi cổ phiếu du thuyền (RCL, Carnival, NCL) giảm ~2%-3% vì lo ngại bất ổn tuyến hành trình mùa đông cao điểm.",
                "2. Kênh Quốc phòng, Vũ khí chính xác & ISR (SOUTHCOM): Chiến dịch dùng F-35 Lightning II (LMT) và 32 đạn dẫn đường chính xác củng cố tâm lý phòng thủ và nhu cầu bổ sung đạn dược (RTX, GD) cùng trinh sát/liên lạc chiến trường (PLTR, SPCX).",
                "3. Kênh Dầu khí, Vận tải biển & Tài sản trú ẩn: Dầu thô nhích tăng vì phần bù rủi ro Vịnh Mexico và chi phí bảo hiểm chiến tranh qua Eo biển Florida/Yucatán (ảnh hưởng tàu LNG/hàng hóa); vàng và USD hưởng lực mua trú ẩn, còn S&P 500 futures giảm ~0,5% và Nasdaq 100 futures giảm >1% trong thanh khoản cuối năm.",
            ],
            "regional_split": [
                {
                    "region": "Hàng không & Du thuyền Mỹ (AAL, DAL, UAL, RCL, BKNG, ABNB)",
                    "verdict": "Chịu tác động tiêu cực tức thì do FAA đóng không phận & tâm lý mùa du lịch đông",
                    "detail": "AAL (hub Miami) chịu đòn trực diện nhất vì hủy chuyến ngay lập tức; RCL và nhóm du thuyền mất 2%-3% vì rủi ro tuyến Caribe mùa cao điểm. Nhóm hàng không Châu Âu (RYAAY, LHAG, FIA1S, NAS) chỉ chịu gián tiếp qua phần bù giá dầu.",
                },
                {
                    "region": "Quốc phòng & An ninh mạng Mỹ (LMT, RTX, GD, PLTR, SPCX, Cyber)",
                    "verdict": "Hưởng lợi phòng thủ ngắn hạn và nhu cầu bổ sung đạn dược/ISR",
                    "detail": "LMT trực tiếp gắn với F-35 Lightning II thực hiện không kích; RTX/GD liên quan đến bù đắp kho đạn chính xác; PLTR/SPCX hưởng lợi ISR & vệ tinh SOUTHCOM; nhóm an ninh mạng (PANW, CRWD, FTNT, ZS, NET) có thêm động lực phòng thủ trước nguy cơ trả đũa mạng bất đối xứng.",
                },
                {
                    "region": "Năng lượng, Vận tải & Vàng (XOM, CVX, COP, NEM, LUG, B vs. EU/Châu Á)",
                    "verdict": "Phần bù rủi ro nhẹ - Không phải cú sốc nguồn cung dầu toàn cầu",
                    "detail": "Khác với eo biển Hormuz, Cuba là nước nhập khẩu ròng dầu mỏ và chỉ sản xuất ~40.000 thùng/ngày. Do đó đà tăng của dầu/vàng chủ yếu phản ánh tâm lý sợ leo thang lan rộng tại Caribe và chi phí bảo hiểm tàu qua eo biển Florida/Yucatán.",
                },
            ],
            "counter_thesis": [
                "Không phải cú sốc nguồn cung dầu: Cuba chỉ sản xuất ~40.000 thùng/ngày và vốn đã bị phong tỏa năng lượng trước đó, nên tác động cơ bản lên cân bằng cung-cầu dầu toàn cầu rất nhỏ trừ khi xung đột lan ra toàn vùng Caribe.",
                "Rào cản chính trị nội bộ & trung gian hòa giải: Nghị sĩ cả hai đảng Mỹ đang chất vấn việc không xin phép Quốc hội (AUMF/War Powers), trong khi CARICOM và Mexico đề nghị làm trung gian - có thể kìm hãm leo thang kéo dài.",
                "Thanh khoản mỏng dịp lễ cuối năm: Phản ứng đầu phiên (S&P 500 -0,5%, du thuyền -2% đến -3%) dễ bị khuếch đại quá mức trong phiên giao dịch vắng cuối tháng 12.",
            ],
            "watch_indicators": [
                "Thời điểm FAA mở lại không phận thương mại Cuba và số chuyến hủy tại hub Miami của AAL/DAL/UAL",
                "Phản ứng trả đũa từ Havana hoặc đòn không kích tiếp theo từ SOUTHCOM Mỹ",
                "Tỷ lệ hủy/đặt mới tour du thuyền Caribe mùa đông (RCL) và phí bảo hiểm chiến tranh qua eo biển Florida/Yucatán",
                "Phiên bỏ phiếu hoặc tranh luận AUMF / War Powers tại Quốc hội Mỹ và nỗ lực hòa giải từ Mexico/CARICOM",
            ],
        },
    },
]

ASIA_INTL_SLUGS = {"tsm", "skhy", "grab", "cnq", "b", "chkp", "9984"}
EU_SLUGS = {"nvo", "azn", "ryaay", "eqnr", "sheli"}

INDICATORS = [
    {
        "id": "core_pce",
        "name": "Core PCE (% YoY)",
        "role": "Mục tiêu số 1 của Fed",
        "min": 0.5,
        "max": 5.0,
        "step": 0.1,
        "default": 2.4,
        "unit": "%",
        "zones": [
            {"from": 0.5, "to": 1.8, "tone": "pos", "label": "< 1,8% Giảm phát", "effect": "Mở cửa cắt lãi mạnh / Nới lỏng"},
            {"from": 1.8, "to": 2.2, "tone": "neutral", "label": "1,8-2,2% Mục tiêu", "effect": "Vùng Goldilocks cân bằng ~2%"},
            {"from": 2.2, "to": 3.0, "tone": "warn", "label": "2,2-3,0% Dai dẳng", "effect": "Trì hoãn hạ lãi / Neo lãi cao"},
            {"from": 3.0, "to": 5.0, "tone": "neg", "label": "> 3,0% Quá nóng", "effect": "Nguy cơ tăng lãi / WACC cao"},
        ],
        "cb_target": "Fed nhắm Core PCE 2,0% (trọng số nhà ở ~15%, tính cả hiệu ứng thay thế hàng hóa); ECB nhắm Eurozone HICP 2,0%; Riksbank nhắm CPIF 2,0%.",
        "rate_transmission": "Quyết định trực tiếp hàm phản ứng của FOMC. Nếu Core PCE neo trên 2,6% nhiều tháng liên tiếp, Fed không thể hạ lãi nhanh, giữ lợi suất US 2Y và chi phí chiết khấu WACC ở mức cao.",
        "pitfall": "Cần bóc tách lạm phát hàng hóa (Goods) đang giảm hay tăng do thuế quan khỏi dịch vụ lõi trừ nhà ở (Supercore Services) gắn với tiền lương.",
    },
    {
        "id": "cpi",
        "name": "CPI Toàn phần (% YoY)",
        "role": "Tâm lý Thị trường & Trái phiếu",
        "min": 0.5,
        "max": 6.0,
        "step": 0.1,
        "default": 2.7,
        "unit": "%",
        "zones": [
            {"from": 0.5, "to": 2.0, "tone": "pos", "label": "< 2,0% Hạ nhiệt", "effect": "Lợi suất 10Y giảm / Hỗ trợ định giá"},
            {"from": 2.0, "to": 2.6, "tone": "neutral", "label": "2,0-2,6% Ổn định", "effect": "Tương thích lộ trình giữ/cắt nhẹ"},
            {"from": 2.6, "to": 3.5, "tone": "warn", "label": "2,6-3,5% Căng thẳng", "effect": "Áp lực giữ lãi cao & tăng lợi suất 10Y"},
            {"from": 3.5, "to": 6.0, "tone": "neg", "label": "> 3,5% Bùng phát", "effect": "Bán tháo trái phiếu / Diều hâu mạnh"},
        ],
        "cb_target": "CPI không phải thước đo chính thức số 1 của Fed nhưng ra sớm hơn PCE ~2 tuần; tại Châu Âu, HICP toàn phần/lõi lại là thước đo chính thức của ECB.",
        "rate_transmission": "Tạo cú sốc tức thì lên lợi suất US 2Y/10Y và chỉ số USD (DXY) ngay giờ công bố, đồng thời kéo kỳ vọng lạm phát hộ gia đình qua giá xăng dầu và thực phẩm.",
        "pitfall": "CPI Mỹ có trọng số tiền thuê nhà (Shelter ~35%) phản ánh chậm hơn giá thuê thị trường thực 9-12 tháng, dễ khiến thị trường đánh giá nhầm xu hướng lạm phát hiện tại.",
    },
    {
        "id": "ppi",
        "name": "PPI - Giá Sản xuất (% YoY)",
        "role": "Dẫn dắt Lạm phát (Leading 1-3 tháng)",
        "min": -1.5,
        "max": 7.0,
        "step": 0.1,
        "default": 2.3,
        "unit": "%",
        "zones": [
            {"from": -1.5, "to": 0.5, "tone": "pos", "label": "< 0,5% Giảm chi phí", "effect": "Nới biên doanh nghiệp & báo dịu PCE"},
            {"from": 0.5, "to": 2.2, "tone": "neutral", "label": "0,5-2,2% Cân bằng", "effect": "Ít áp lực đẩy giá sang người mua"},
            {"from": 2.2, "to": 4.0, "tone": "warn", "label": "2,2-4,0% Nóng dần", "effect": "Dẫn truyền dần sang CPI/PCE sau 1-3 tháng"},
            {"from": 4.0, "to": 7.0, "tone": "neg", "label": "> 4,0% Sốc đầu vào", "effect": "Chi phí thuế quan/dầu đẩy lãi neo cao"},
        ],
        "cb_target": "Không có mục tiêu riêng, nhưng nhiều cấu phần PPI dịch vụ (y tế bệnh viện, vé máy bay, phí quản lý danh mục) chảy thẳng vào công thức tính Core PCE của Fed.",
        "rate_transmission": "Báo trước xu hướng chi phí tại cổng nhà máy và dịch vụ bán buôn trước 1-3 tháng. PPI bật tăng cùng giá dầu/thuế quan buộc thị trường nâng dự báo Core PCE kỳ tới.",
        "pitfall": "Nếu PPI tăng mạnh nhưng CPI đi ngang, nghĩa là doanh nghiệp KHÔNG chuyển được giá sang người tiêu dùng -> biên lợi nhuận gộp cổ phiếu sản xuất/bán lẻ sẽ bị nén nặng.",
    },
    {
        "id": "pmi",
        "name": "ISM PMI Sản xuất & Dịch vụ (Điểm)",
        "role": "Dẫn dắt Chu kỳ (Leading 1-2 quý)",
        "min": 38.0,
        "max": 62.0,
        "step": 0.5,
        "default": 51.5,
        "unit": " điểm",
        "zones": [
            {"from": 38.0, "to": 45.0, "tone": "neg", "label": "< 45 Co hẹp sâu", "effect": "Tín hiệu suy thoái -> Fed buộc cắt lãi khẩn"},
            {"from": 45.0, "to": 50.0, "tone": "warn", "label": "45-50 Dưới ngưỡng 50", "effect": "Hoạt động chậm lại -> Nghiêng hạ lãi"},
            {"from": 50.0, "to": 55.0, "tone": "pos", "label": "50-55 Mở rộng khỏe", "effect": "Tăng trưởng cân bằng hỗ trợ lợi nhuận"},
            {"from": 55.0, "to": 62.0, "tone": "warn", "label": "> 55 Quá nóng", "effect": "Đơn hàng dồn đẩy giá đầu vào & lãi cao"},
        ],
        "cb_target": "Mốc 50,0 điểm là ranh giới mở rộng hay thu hẹp. Fed và ECB theo dõi sát chỉ số phụ New Orders (đơn hàng mới) và Prices Paid (giá đầu vào) trong bộ PMI hàng tháng.",
        "rate_transmission": "Đi trước GDP 1-2 quý. Khi PMI tụt dưới 47 kéo dài, kỳ vọng cắt giảm lãi suất bùng lên nhanh bất chấp số liệu GDP quá khứ còn dương; ngược lại PMI > 55 làm lãi suất dài hạn giữ cao.",
        "pitfall": "Kinh tế Mỹ/Châu Âu hiện đại chiếm >70% là dịch vụ: PMI Sản xuất (ISM Manufacturing) có thể dưới 50 suốt nhiều quý trong khi PMI Dịch vụ > 52 vẫn giữ việc làm và lạm phát cao.",
    },
    {
        "id": "gdp",
        "name": "Real GDP (% YoY)",
        "role": "Đồng thời / Trễ (Lagging theo quý)",
        "min": -2.0,
        "max": 5.0,
        "step": 0.1,
        "default": 2.2,
        "unit": "%",
        "zones": [
            {"from": -2.0, "to": 0.5, "tone": "neg", "label": "< 0,5% Nguy cơ suy thoái", "effect": "Cắt lãi mạnh hỗ trợ thanh khoản"},
            {"from": 0.5, "to": 1.7, "tone": "warn", "label": "0,5-1,7% Chậm lại", "effect": "Dư địa nới lỏng dần nếu lạm phát ổn"},
            {"from": 1.7, "to": 2.8, "tone": "pos", "label": "1,7-2,8% Tiềm năng", "effect": "Tăng trưởng khỏe (Mỹ ~2% / EU ~1,5%)"},
            {"from": 2.8, "to": 5.0, "tone": "warn", "label": "> 2,8% Quá nóng", "effect": "Cầu kéo lạm phát -> Khó cắt lãi"},
        ],
        "cb_target": "Ước tính tăng trưởng tiềm năng dài hạn của Mỹ ~1,8%-2,2%/năm và Eurozone ~1,2%-1,5%/năm. Chênh lệch GDP Mỹ vs. EU giải thích sự phân kỳ lãi suất Fed vs. ECB.",
        "rate_transmission": "Khi Real GDP tăng trên 2,5%-3% cùng thất nghiệp thấp, Fed cho rằng lãi suất hiện tại chưa đủ thắt chặt và giữ nguyên hoặc nâng thêm; ngược lại GDP < 1% mở đường cắt lãi.",
        "pitfall": "GDP là 'gương chiếu hậu' công bố chậm sau khi hết quý và sửa số 3 lần. Đợi GDP âm 2 quý mới hành động thường bị trễ 3-6 tháng so với thị trường cổ phiếu và trái phiếu.",
    },
    {
        "id": "unemp",
        "name": "Tỷ lệ Thất nghiệp Mỹ U-3 (%)",
        "role": "Nhiệm vụ kép thứ 2 của Fed",
        "min": 3.0,
        "max": 7.0,
        "step": 0.1,
        "default": 4.1,
        "unit": "%",
        "zones": [
            {"from": 3.0, "to": 3.8, "tone": "warn", "label": "< 3,8% Quá chặt", "effect": "Áp lực tăng lương -> Fed diều hâu"},
            {"from": 3.8, "to": 4.4, "tone": "pos", "label": "3,8-4,4% Cân bằng", "effect": "Toàn dụng không gây sốc lương"},
            {"from": 4.4, "to": 5.0, "tone": "warn", "label": "4,4-5,0% Hạ nhiệt", "effect": "Ưu tiên bảo vệ việc làm -> Cắt lãi"},
            {"from": 5.0, "to": 7.0, "tone": "neg", "label": "> 5,0% Sahm Trigger", "effect": "Cắt lãi khẩn cấp / Nợ xấu NCO tăng"},
        ],
        "cb_target": "Fed có nhiệm vụ kép (Dual Mandate: Ổn định giá & Toàn dụng việc làm, NAIRU ~4,0%-4,2%); ECB và Riksbank ưu tiên lạm phát hơn nhưng vẫn theo dõi thất nghiệp Eurozone/Thụy Điển.",
        "rate_transmission": "Khi U-3 tăng +0,5 điểm % so với đáy 12 tháng (Quy tắc Sahm), lịch sử cho thấy suy thoái sắp xảy ra và Fed lập tức xoay trục cắt lãi mạnh, bỏ qua nỗi lo lạm phát ngắn hạn.",
        "pitfall": "Phải phân biệt thất nghiệp tăng do nhiều người mới gia nhập lực lượng lao động (tích cực cho cung) với thất nghiệp tăng do sa thải hàng loạt (kiểm tra thêm NFP và đơn trợ cấp thất nghiệp).",
    },
    {
        "id": "yc_10_2",
        "name": "Đường cong Lợi suất US 10Y - 2Y (%)",
        "role": "Tín hiệu Trái phiếu & NIM Ngân hàng",
        "min": -1.2,
        "max": 2.0,
        "step": 0.05,
        "default": 0.45,
        "unit": "%",
        "zones": [
            {"from": -1.2, "to": -0.25, "tone": "neg", "label": "< -0,25% Đảo ngược sâu", "effect": "Nén NIM ngân hàng / Báo suy thoái"},
            {"from": -0.25, "to": 0.2, "tone": "warn", "label": "-0,25..+0,20% Phẳng", "effect": "Chuyển pha nhạy cảm cho tài chính"},
            {"from": 0.2, "to": 1.2, "tone": "pos", "label": "+0,20..+1,20% Dốc chuẩn", "effect": "Mở rộng NIM ngân hàng Mỹ khi kinh tế ổn"},
            {"from": 1.2, "to": 2.0, "tone": "warn", "label": "> +1,20% Dốc gắt", "effect": "Lo thâm hụt/lạm phát dài hạn hoặc cắt khẩn"},
        ],
        "cb_target": "Phản ánh chênh lệch giữa kỳ vọng lãi suất điều hành 2 năm tới (2Y) và tăng trưởng + lạm phát + rủi ro tài khóa dài hạn (10Y). Ngân hàng huy động ngắn (2Y) và cho vay dài (10Y).",
        "rate_transmission": "Khi đường cong đảo ngược âm, tín dụng thắt chặt tự nhiên (ngân hàng ngại cho vay). Khi đường cong dốc bình thường nhưng không kèm suy thoái, ngân hàng Mỹ như JPM/WFC đạt hiệu quả NIM tối ưu.",
        "pitfall": "Bẫy kinh điển nhất phố Wall: Suy thoái thường KHÔNG nổ ra lúc 10Y-2Y âm sâu nhất, mà thường bắt đầu ngay lúc đường cong dốc dương trở lại (Bull Steepening) do 2Y lao dốc khi Fed phải cắt lãi gấp.",
    },
    {
        "id": "hy_spread",
        "name": "US High Yield Credit Spread (bps)",
        "role": "Nhiệt kế Rủi ro Tín dụng & Tái cấp vốn",
        "min": 220,
        "max": 900,
        "step": 10,
        "default": 340,
        "unit": " bps",
        "zones": [
            {"from": 220, "to": 320, "tone": "pos", "label": "< 320 bps Rất lỏng", "effect": "Tín dụng dồi dào (nhưng ít đệm an toàn)"},
            {"from": 320, "to": 450, "tone": "neutral", "label": "320-450 bps Bình thường", "effect": "Hoạt động đảo nợ doanh nghiệp thông suốt"},
            {"from": 450, "to": 650, "tone": "warn", "label": "450-650 bps Căng thẳng", "effect": "Ép nhóm nợ cao (AAL, CRWV, KLAR, SOFI)"},
            {"from": 650, "to": 900, "tone": "neg", "label": "> 650 bps Khủng hoảng", "effect": "Tắc nghẽn tín dụng -> Fed bơm thanh khoản"},
        ],
        "cb_target": "Đo phần bù rủi ro trái phiếu doanh nghiệp dưới chuẩn đầu tư (Junk Bonds) so với Trái phiếu Kho bạc Mỹ. Đây là chỉ báo dẫn dắt điều kiện tài chính thực tế (Financial Conditions).",
        "rate_transmission": "Dù Fed chưa tăng thêm lãi, nhưng nếu HY Spread vọt qua 500-600 bps thì chi phí vay thực của doanh nghiệp đã tăng tương đương vài lần tăng lãi, buộc Fed dừng thắt chặt hoặc nới lỏng.",
        "pitfall": "Khi HY Spread xuống dưới 280-300 bps, thị trường tín dụng đang định giá kịch bản hoàn hảo với biên an toàn bằng 0 - rất dễ giãn sốc khi có sự cố lợi nhuận bất ngờ.",
    },
]


def infer_region(st):
    slug = st["slug"]
    cur = st.get("currency") or "USD"
    if slug in ASIA_INTL_SLUGS:
        return "Châu Á & Quốc tế"
    if cur in ("EUR", "SEK", "NOK", "DKK", "GBP", "GBp", "CHF") or slug in EU_SLUGS:
        return "Châu Âu & Bắc Âu"
    return "Mỹ (US)"

# Explicit company-specific overrides: slug -> {scenario_id: (score, reason)}
COMPANY_OVERRIDES = {
    "nvda": {
        "fed_hike": (1, "Tiền mặt ròng khổng lồ và biên gộp ~75% giúp miễn nhiễm lãi vay, dù WACC cao giới hạn mở rộng bội số."),
        "trade_war_tariffs": (-3, "S. 6088 (AI OVERWATCH) luật hóa lệnh cấm xuất khẩu chip AI cao cấp (Blackwell/Vera Rubin) sang Trung Quốc/HK/Macau (bỏ miễn trừ chung), kèm Chip Security định vị phần cứng trong 1 năm và mức phạt gấp 4x (thời hiệu 10 năm).", "Cầu AI tại Mỹ và đồng minh vẫn rất lớn, nhưng rủi ro kiểm toán lô hàng Đài Loan/ĐNÁ và mất hoàn toàn doanh thu data center Trung Quốc đè nặng định giá."),
        "geopolitics_nato": (-2, "Phụ thuộc chuỗi đúc chip tiên tiến và đóng gói CoWoS tại TSMC Đài Loan nếu căng thẳng eo biển leo thang."),
        "ai_capex_slowdown": (-3, "Chịu tác động trực diện nhất nếu Hyperscalers ($107,6B Data Center/quý) chậm giải ngân hoặc chuyển sang ASIC nội bộ."),
    },
    "goog": {
        "fed_hike": (1, "Dòng tiền tự do và tiền mặt lớn bảo vệ bảng cân đối, dù chi phí vốn cao ép thị trường soi kỹ ROI CapEx AI."),
        "trade_war_tariffs": (-1, "Điều khoản RASA (quy định trong 60 ngày) và Chip Security trong S. 6088 tăng gánh nặng tuân thủ khi khách hàng quốc tế thuê hạ tầng Google Cloud/TPU từ xa.", "Rủi ro trực tiếp nhỏ hơn nhóm phần cứng vì doanh thu quảng cáo và cloud nội địa Mỹ/đồng minh chiếm áp đảo."),
        "us_elections_policy": (-2, "Nhạy cảm trực tiếp với phán quyết phân tách hoặc hạn chế độc quyền Search/AdTech của DOJ Mỹ."),
        "ai_capex_slowdown": (-1, "Cloud/TPU tăng trưởng chậm lại, nhưng giảm áp lực khấu hao khổng lồ lên mảng Search cốt lõi."),
        "usd_surge": (-2, "Hơn 50% doanh thu quảng cáo quốc tế chịu lực cản quy đổi tỷ giá khi DXY tăng mạnh."),
    },
    "amzn": {
        "fed_hike": (-1, "Siêu chu kỳ CapEx ~$220B đưa FCF TTM âm -$42,4B và tổng nợ $173,1B khiến chi phí vốn tăng làm giảm dòng tiền ròng."),
        "trade_war_tariffs": (-2, "Chịu kép: thuế quan hàng nhập khẩu Trung Quốc đội giá vốn bán lẻ bên thứ ba, đồng thời AWS chịu điều tiết RASA (60 ngày) của S. 6088 về quyền truy cập từ xa vào cụm GPU AI.", "AWS vẫn có vị thế dẫn đầu ở khách hàng doanh nghiệp Mỹ/EU ít dính rủi ro lệnh cấm."),
        "us_elections_policy": (-1, "Áp lực kiện chống độc quyền FTC đối với hệ sinh thái Marketplace/Prime và quy định lao động kho vận."),
        "ai_capex_slowdown": (1, "Nếu toàn ngành hãm CapEx, áp lực đốt tiền hạ tầng giảm nhẹ và AWS giữ biên nhờ khách hàng doanh nghiệp ổn định."),
    },
    "mu": {
        "trade_war_tariffs": (-2, "Rủi ro trả đũa thương mại Trung Quốc và mốc hết hạn tạm dừng lệnh cấm khoáng sản (gallium, germanium, antimon, graphite) ngày 27/01/2027 sau khi S. 6088 thông qua.", "Mở rộng nhà máy nội địa Mỹ tại Idaho/NY cùng $134B hợp đồng SCA và nhu cầu HBM4 phương Tây là lá chắn chiến lược dài hạn."),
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
        "fed_hike": (2, "CASA ~$655B giá rẻ và bảng cân đối pháo đài mở rộng NII trực tiếp khi lãi suất USD neo cao với đường cong dốc bình thường.", "Phản tác dụng nếu đường cong lợi suất đảo ngược kéo dài (deposit beta tăng mạnh) hoặc kinh tế gãy đẩy nợ xấu thẻ tín dụng/CRE tăng vọt."),
        "fed_cut": (-1, "Hạ lãi suất bào mòn dần biên NIM trên nguồn tiền gửi giá rẻ của JPM.", "Hỗ trợ bù đắp qua phục hồi phí ngân hàng đầu tư (IB/M&A), phát hành vốn và giảm trích lập rủi ro tín dụng nếu là hạ cánh mềm."),
        "us_elections_policy": (2, "Nới lỏng khung vốn Basel III Endgame và hoạt động M&A dưới Quốc hội thân thiện giúp CIB bứt phá.", "Nếu Quốc hội thúc đẩy áp trần lãi suất thẻ tín dụng hoặc siết quy định phí ngân hàng bán lẻ, biên mảng tiêu dùng sẽ thu hẹp."),
        "credit_recession": (-1, "Phải trích lập dự phòng nợ xấu thẻ tín dụng/CRE tăng khi tỷ lệ thất nghiệp đi lên.", "Pháo đài vốn 2,89x P/TBV và thanh khoản lớn giúp JPM hút tiền gửi chạy trốn từ ngân hàng nhỏ và thâu tóm thị phần."),
    },
    "ntrs": {
        "fed_hike": (2, "Ngân hàng lưu ký tổ chức tại Mỹ hưởng trực tiếp lợi suất ngắn hạn trên lượng tiền gửi thanh khoản lớn với rủi ro tín dụng rất thấp.", "Khách hàng định chế có thể rút tiền gửi không lãi suất chuyển sang quỹ thị trường tiền tệ (MMF) nếu chênh lệch lãi quá rộng."),
        "fed_cut": (-2, "Nhạy cảm lớn với hạ lãi ngắn hạn USD vì thu nhập lãi ròng (NII) phụ thuộc cao vào spread tiền gửi thanh khoản tổ chức.", "Thị trường cổ phiếu và trái phiếu tăng giá theo lãi giảm giúp giá trị tài sản lưu ký/quản lý (AUC/AUM) và thu phí dịch vụ hồi phục."),
        "credit_recession": (0, "Mô hình lưu ký tổ chức ít rủi ro vỡ nợ cho vay truyền thống so với ngân hàng bán lẻ/CRE.", "Thị trường chứng khoán giảm sâu trong suy thoái kéo AUM/AUC đi xuống và khách hàng tổ chức giảm hoạt động giao dịch FX."),
    },
    "wfc": {
        "fed_hike": (1, "Cơ sở tiền gửi bán lẻ nội địa Mỹ lớn giúp cải thiện NII khi tài sản cho vay định giá lại theo lãi suất cao.", "Áp lực cạnh tranh lãi huy động (deposit beta) và phơi nhiễm bất động sản thương mại văn phòng Mỹ (Office CRE) giới hạn mức hưởng lợi ròng."),
        "fed_cut": (-1, "Hạ lãi suất gây áp lực nén dần NIM trên tệp tiền gửi bán lẻ Mỹ.", "Sau khi dỡ bỏ trần tài sản Fed, lãi giảm kích thích mạnh vay thế chấp mua nhà, cho vay thương mại và mở rộng mảng CIB."),
        "credit_recession": (-2, "Ngân hàng bán lẻ và cho vay thương mại Mỹ chịu trích lập dự phòng nợ xấu thẻ, ô tô và Office CRE tăng trong suy thoái.", "Thụ hưởng phần nào từ việc đã xóa trần tài sản $1,95T để đa dạng hóa sang nguồn thu phí."),
    },
    "bac": {
        "fed_hike": (1, "Mạng lưới tiền gửi bán lẻ Mỹ quy mô lớn hỗ trợ NII dài hạn khi danh mục trái phiếu lãi thấp cũ đáo hạn dần.", "Hai mặt rõ nét: nắm danh mục trái phiếu dài hạn HTM/AFS khổng lồ nên mỗi đợt lợi suất tăng sốc đều làm phình lỗ sổ sách chưa thực hiện (AOCI/HTM) và hạn chế linh hoạt vốn."),
        "fed_cut": (0, "Tác động 2 chiều cân bằng: NII chịu áp lực nén khi Fed hạ lãi suất nhưng lợi suất giảm giúp xóa bớt hàng chục tỷ USD lỗ sổ sách trên danh mục trái phiếu dài hạn HTM.", "Nếu Fed cắt lãi vì suy thoái kinh tế thay vì hạ cánh mềm, tăng trưởng tín dụng chậm lại và nợ xấu tiêu dùng sẽ xóa sạch lợi ích từ trái phiếu."),
        "credit_recession": (-2, "Nhạy cảm với suy thoái tiêu dùng Mỹ (cho vay thẻ, ô tô) và tăng trưởng tín dụng thương mại chậm lại.", "Bảng cân đối tiền gửi lớn và mảng quản lý gia sản Merrill giúp giữ doanh thu phí nền."),
    },
    "c": {
        "fed_hike": (0, "Mảng Services/TTS quản lý thanh khoản USD toàn cầu hưởng lợi lãi suất cao, nhưng bị trung hòa bởi rủi ro tín dụng bán lẻ.", "Mảng thẻ tín dụng Mỹ (US Personal Banking) đối mặt tỷ lệ xóa nợ (NCO) tăng cao và hoạt động tư vấn IB/M&A chững lại."),
        "fed_cut": (1, "Hạ lãi suất giúp giảm áp lực nợ xấu thẻ tín dụng Mỹ (NCO) và kích hoạt lại thương vụ IB/phát hành nợ cho mảng Banking.", "Thu nhập lãi thuần mảng quản lý tiền mặt Services/TTS sẽ giảm nhẹ khi lãi suất USD hạ nhiệt."),
        "trade_war_tariffs": (-1, "Mạng lưới thanh toán thương mại xuyên biên giới TTS tại >90 quốc gia chịu rủi ro nếu khối lượng giao thương Á-Mỹ-Âu suy giảm.", "Biến động FX và tái cấu trúc chuỗi cung ứng đồng thời tạo nhu cầu phòng hộ ngoại hối cho khách hàng tập đoàn đa quốc gia."),
        "credit_recession": (-2, "Danh mục thẻ tín dụng bán lẻ tại Mỹ có độ nhạy cao hơn nhóm G-SIB ngang hàng khi thất nghiệp tăng.", "Tiến độ tái cấu trúc cắt chi phí và thu hẹp thị trường tiêu dùng quốc tế giúp giảm bớt độ phức tạp rủi ro."),
    },
    "dbk": {
        "fed_hike": (1, "Ngân hàng Đức không hưởng trực tiếp lãi cho vay EUR từ Fed, nhưng biến động lãi suất/FX thúc đẩy doanh thu giao dịch FIC và chênh lệch USD giữ sàn lãi ECB.", "Chi phí huy động bán buôn USD tăng, hoạt động M&A/phát hành trầm lắng và danh mục CRE tại Mỹ chịu áp lực trích lập."),
        "fed_cut": (0, "Độ nhạy lãi thuần (NII) chủ yếu phụ thuộc vào lộ trình của ECB tại Khu vực đồng Euro hơn là Fed; hạ lãi toàn cầu hỗ trợ phục hồi Origination & Advisory và DWS.", "Nếu ECB cắt lãi nhanh theo đà giảm tăng trưởng Đức, biên NIM mảng Corporate/Private Bank sẽ thu hẹp."),
        "geopolitics_nato": (1, "Hưởng lợi gián tiếp từ làn sóng tái vũ trang và nhu cầu tài trợ hạ tầng công nghiệp/quốc phòng của Đức.", "Kinh tế Đức nhạy cảm cao với đứt gãy thương mại toàn cầu và giá khí đốt công nghiệp."),
        "credit_recession": (-2, "Suy thoái công nghiệp Châu Âu và phơi nhiễm CRE Mỹ làm tăng mạnh trích lập dự phòng rủi ro tín dụng (LLP).", "Mảng FICC có thể hưởng lợi từ biến động lãi suất/FX nhưng không đủ bù rủi ro suy giảm chất lượng tài sản."),
    },
    "seba": {
        "fed_hike": (1, "Tác động gián tiếp: lãi USD cao gây áp lực giữ lãi Riksbank neo cao lâu hơn và hỗ trợ mảng giao dịch ngoại hối/lãi suất doanh nghiệp Bắc Âu.", "Fed không điều hành lãi SEK; chi phí tài trợ vốn USD tăng và rủi ro tái cấp vốn doanh nghiệp/CRE Bắc Âu gia tăng."),
        "fed_cut": (-1, "Lãi suất toàn cầu giảm kéo Riksbank/ECB cắt lãi nhanh hơn, nén biên NIM trên tiền gửi doanh nghiệp lớn của SEB.", "Kích hoạt lại mạnh mẽ mảng ngân hàng đầu tư (M&A/ECM) và giảm áp lực nợ xấu BĐS thương mại Bắc Âu."),
        "credit_recession": (-1, "Doanh nghiệp công nghiệp xuất khẩu Bắc Âu và bất động sản thương mại giảm nhu cầu vay vốn và nhích nợ xấu.", "Bảng cân đối vốn CET1 dày và tệp khách hàng doanh nghiệp hạng đầu Bắc Âu giữ ROE ổn định tương đối."),
    },
    "ndase": {
        "fed_hike": (1, "Hưởng gián tiếp nếu ECB và Riksbank trì hoãn hạ lãi suất để chống lạm phát nhập khẩu từ đồng USD mạnh, giữ sàn NIM toàn Bắc Âu.", "Không hưởng lợi trực tiếp từ Fed như ngân hàng Mỹ; mặt bằng lãi cao kéo dài làm nguội nhu cầu vay mua nhà tại 4 nước Bắc Âu."),
        "fed_cut": (-1, "Chu kỳ cắt lãi tại ECB và Riksbank làm hạ dần NIM ở cả 4 thị trường Bắc Âu (Phần Lan, Thụy Điển, Đan Mạch, Na Uy).", "Hạ chi phí lãi vay kích thích giao dịch bất động sản dân cư, quản lý tài sản Wealth và giữ chất lượng tài sản tốt."),
        "credit_recession": (-1, "Đa dạng hóa 4 nền kinh tế Bắc Âu giúp phân tán rủi ro nhưng vẫn chịu chậm tăng trưởng tín dụng khi suy thoái.", "Mô hình ngân hàng đa năng chi phí thấp và tỷ lệ bao phủ dự phòng tốt hỗ trợ cổ tức tiền mặt."),
    },
    "shba": {
        "fed_hike": (0, "Tác động 2 chiều: lãi suất cao hỗ trợ NIM ngắn hạn tại Thụy Điển/Anh nhưng Fed không trực tiếp quyết định lãi suất SEK.", "Phơi nhiễm cao nhất nhóm vào BĐS thương mại (CRE) Thụy Điển và vay thế chấp kỳ hạn ngắn/thả nổi; lãi neo cao kéo dài dễ biến lợi NIM thành rủi ro nợ xấu CRE."),
        "fed_cut": (0, "Lãi suất giảm (nếu Riksbank cắt theo) giải tỏa áp lực vỡ nợ cho danh mục BĐS thương mại Thụy Điển và hộ gia đình vay thả nổi.", "Biên NIM vay thế chấp thả nổi bị nén rất nhanh ngay sau mỗi đợt hạ lãi suất điều hành."),
        "credit_recession": (-1, "Suy thoái công nghiệp Bắc Âu đe dọa tỷ lệ lấp đầy văn phòng và khả năng trả nợ của các công ty CRE Thụy Điển.", "Kỷ luật thẩm định tín dụng phân quyền tại chi nhánh giúp tỷ lệ nợ xấu lịch sử của Handelsbanken thuộc nhóm thấp nhất Châu Âu."),
    },
    "sweda": {
        "fed_hike": (0, "Hoạt động chủ yếu bằng SEK/EUR (Thụy Điển & Baltic), chịu chi phối của Riksbank/ECB chứ không hưởng lợi trực tiếp từ lãi suất Fed.", "Khách hàng Thụy Điển vay thế chấp lãi thả nổi/kỳ hạn ngắn chịu sốc dòng tiền rất nhanh nếu lãi suất nội địa buộc neo cao theo Fed."),
        "fed_cut": (0, "Riksbank/ECB hạ lãi suất giúp khách hàng vay mua nhà tại Thụy Điển và vùng Baltic giảm áp lực chi trả.", "Là ngân hàng bán lẻ/tiết kiệm thuần, Swedbank có độ nhạy nén NIM mạnh khi lãi suất điều hành đi xuống."),
        "geopolitics_nato": (-1, "Phơi nhiễm thị trường vùng Baltic (Estonia, Latvia, Lithuania) tạo mức chiết khấu rủi ro địa chính trị Đông Âu.", "Vùng Baltic đang hưởng lợi đầu tư an ninh NATO và dòng vốn tái cơ cấu hạ tầng Châu Âu."),
    },
    "danske": {
        "fed_hike": (0, "Vận hành theo lãi suất Danmarks Nationalbank (neo tỷ giá EUR) và mô hình thế chấp trái phiếu bảo đảm Realkredit (chuyển tiếp lãi suất) nên ít nhạy NIM trực tiếp với Fed.", "Lãi suất toàn cầu tăng cao làm giảm khối lượng vay mua nhà mới và tăng áp lực trả nợ doanh nghiệp Bắc Âu."),
        "fed_cut": (0, "Lãi suất EUR/DKK giảm kích thích hoạt động chuyển đổi vay thế chấp Realkredit (remortgaging) mang lại thu nhập phí và giữ nợ xấu thấp.", "Lợi suất tiền gửi thanh khoản của bộ phận Large Corporates & Institutions giảm nhẹ."),
        "credit_recession": (-1, "Suy thoái Châu Âu làm chậm nhu cầu tín dụng doanh nghiệp tại Đan Mạch và Bắc Âu.", "Mô hình trái phiếu bảo đảm Realkredit khớp kỳ hạn và đệm vốn sau xử lý án Estonia giúp ổn định cổ tức."),
    },
    "v": {
        "fed_hike": (0, "Mạng lưới thu phí trên chi tiêu danh nghĩa, ít nắm rủi ro tín dụng nên không chịu gánh nặng dự phòng nợ xấu như ngân hàng.", "Lãi suất neo cao quá lâu làm chững tăng trưởng chi tiêu tùy ý của hộ gia đình sử dụng thẻ tín dụng."),
        "inflation_oil_shock": (2, "Thu phí % trên tổng giá trị thanh toán danh nghĩa giúp doanh thu tự động trượt theo lạm phát giá hàng hóa và nhiên liệu.", "Nếu lạm phát kéo tụt sức mua thực quá sâu dẫn tới suy thoái, số lượng giao dịch xuyên biên giới biên cao có thể chậm lại."),
        "us_elections_policy": (-1, "Rủi ro dự luật cạnh tranh phí quẹt thẻ (Credit Card Competition Act) và giám sát độc quyền thẻ ghi nợ từ Quốc hội/DOJ.", "Khả năng dự luật thông qua hoàn toàn bị hạn chế nếu Quốc hội chia rẽ và các ngân hàng phản đối mạnh."),
    },
    "ma": {
        "fed_hike": (0, "Tương tự Visa, mô hình mạng thanh toán mở ít rủi ro bảng cân đối trực tiếp với lãi suất.", "Lãi cao kìm hãm dòng tiền tiêu dùng xuyên biên giới nếu đồng USD tăng giá cùng lúc."),
        "inflation_oil_shock": (2, "Hưởng lợi tự nhiên từ mặt bằng giá giao dịch danh nghĩa tăng trên toàn cầu.", "Áp lực điều tiết phí interchange tại Châu Âu và Mỹ là rủi ro thường trực."),
        "us_elections_policy": (-1, "Chịu giám sát chính sách về phí thanh toán thẻ (CCCA) tại Mỹ và điều tiết thanh toán tại Châu Âu.", "Mảng dịch vụ giá trị gia tăng (an ninh mạng, dữ liệu) chiếm tỷ trọng tăng dần, giảm phụ thuộc thuần vào phí thẻ."),
    },
    "axp": {
        "fed_hike": (-1, "Khác V/MA, Amex giữ rủi ro tín dụng khép kín trên bảng cân đối nên chi phí vốn huy động và dự phòng thẻ tăng nhẹ.", "Tệp khách hàng thu nhập cao giúp tỷ lệ nợ xấu của AXP vẫn thấp hơn nhiều so với bình quân ngành thẻ Mỹ."),
        "inflation_oil_shock": (2, "Khối lượng chi tiêu doanh nghiệp/du lịch danh nghĩa tăng đẩy doanh thu phí chiết khấu thương nhân.", "Chi phí phần thưởng thẻ (rewards) và tài trợ điểm du lịch có thể nhích lên."),
        "credit_recession": (-1, "Chi tiêu giải trí/công tác doanh nghiệp của khách hàng Platinum giảm trong suy thoái và dự phòng tín dụng tăng.", "Tỷ lệ khách hàng hạng sang giữ dòng phí hội viên định kỳ (annual card fees) ổn định rất cao."),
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
        "cuba_caribbean_crisis": (1, "Dòng tiền trú ẩn vàng hưởng lực đỡ ban đầu sau vụ không kích Havana 28/12/2026.", "Cần lưu ý đà tăng vàng có thể hạ nhiệt nếu căng thẳng được trung gian hòa giải Mexico/CARICOM kìm giữ."),
    },
    "lumi": {
        "fed_cut": (2, "Lãi suất giảm kích thích giá đồng toàn cầu và hạ chi phí phát triển siêu khu mỏ Vicuña với BHP."),
        "inflation_oil_shock": (2, "Đồng là kim loại hưởng lợi trực tiếp từ chu kỳ hàng hóa và điện khí hóa."),
        "credit_recession": (-2, "Giá đồng cực nhạy với sản lượng công nghiệp Trung Quốc và suy thoái toàn cầu."),
    },
    "mtrs": {
        "trade_war_tariffs": (-1, "Rủi ro thuế quan linh kiện công nghiệp xuyên biên giới và chi phí vật liệu đặc chủng khi thương chiến leo thang.", "Bù lại, làn sóng dịch chuyển xây dựng fab bán dẫn và trung tâm dữ liệu về Mỹ/EU hỗ trợ trực tiếp mảng phòng sạch và làm mát Data Center."),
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
        "cuba_caribbean_crisis": (2, "Chiến dịch SOUTHCOM tại Havana (28/12/2026) củng cố vai trò chiến lược của liên lạc vệ tinh Starshield/Starlink.", "Nếu xung đột nhanh chóng hạ nhiệt dưới sức ép Quốc hội Mỹ, động lực định giá thêm sẽ khiêm tốn."),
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
        "trade_war_tariffs": (3, "Căng thẳng đất hiếm Mỹ-Trung sau S. 6088 và mốc hết hạn tạm dừng lệnh cấm khoáng sản 27/01/2027 biến Mountain Pass & nam châm Texas thành tài sản chiến lược được DoD bảo chứng sàn $110/kg.", "Nếu Bắc Kinh bất ngờ gia hạn đình chỉ sau 27/01/2027, kỳ vọng giá đất hiếm ngắn hạn có thể hạ nhiệt."),
        "geopolitics_nato": (3, "Chuỗi cung ứng quốc phòng phương Tây bắt buộc mua đất hiếm ngoài Trung Quốc cho tên lửa/F-35/drone."),
    },
    "uamy": {
        "trade_war_tariffs": (3, "Lệnh tạm dừng cấm xuất khẩu antimon Trung Quốc sang Mỹ hết hạn 27/01/2027 đúng lúc MOFCOM đe dọa trả đũa S. 6088 (331-0), củng cố giá antimon và hợp đồng độc quyền DLA $245M.", "Cần theo dõi rủi ro Bắc Kinh gia hạn tạm thời lần nữa hoặc áp lực chốt lời khi định giá phản ánh quá sớm."),
        "geopolitics_nato": (3, "Antimon là nguyên liệu không thể thay thế trong đạn dược và pin quân sự NATO."),
    },
    "tsm": {
        "trade_war_tariffs": (-2, "Chip Security Act (1 năm) trong S. 6088 tăng gánh nặng truy xuất wafer-đến-gói chip cho các lô AI, cộng thuế quan bán dẫn Mỹ và chi phí Fab Arizona pha loãng biên gộp 3%-4%.", "Vị thế độc quyền N2/N3/CoWoS giúp TSMC có quyền chuyển một phần chi phí tuân thủ sang khách hàng lớn."),
        "geopolitics_nato": (-3, "Rủi ro địa chính trị eo biển Đài Loan là yếu tố chiết khấu lớn nhất lên toàn bộ công suất N2/N3/CoWoS."),
        "ai_capex_slowdown": (-3, "HPC chiếm 68% doanh thu: chậm CapEx AI tác động trực tiếp đến công suất N2/N3 và nâng giá CoWoS."),
        "usd_surge": (2, "Doanh thu định giá bằng USD (79% Bắc Mỹ) trong khi phần lớn chi phí vận hành bằng TWD."),
    },
    "aapl": {
        "trade_war_tariffs": (-3, "Phơi nhiễm nặng nề trước thuế quan Mỹ-Trung (IEEPA/232) và nguy cơ Bắc Kinh trả đũa hậu S. 6088 vì chuỗi lắp ráp iPhone tại Trung Quốc/Ấn Độ và ~17% doanh thu Greater China.", "Khả năng đa dạng hóa dần sang Ấn Độ/Việt Nam và hệ sinh thái Dịch vụ biên cao giúp giảm chấn một phần."),
        "us_elections_policy": (-2, "Chịu sức ép chống độc quyền DOJ với hệ sinh thái iOS/App Store và phí Google mặc định."),
        "usd_surge": (-2, "Gần 60% doanh thu ngoài nước Mỹ chịu tác động quy đổi tỷ giá khi đồng USD tăng mạnh."),
    },
    "skhy": {
        "trade_war_tariffs": (-2, "Bị kẹp giữa việc BIS thu hồi quy chế VEU tại nhà máy Wuxi (Trung Quốc), điều khoản bảo trì thiết bị MATCH Act trong S. 6088 và quy định truy xuất HBM.", "Sức cầu HBM3E/HBM4 tại Mỹ và các đối tác đồng minh (>50% công suất 2027-2028 có LTA) tạo đệm đỡ mạnh."),
        "geopolitics_nato": (-2, "Nhạy cảm với căng thẳng địa chính trị Đông Á và chuỗi đóng gói AI."),
        "ai_capex_slowdown": (-3, "Doanh thu HBM3E/HBM4 chiếm phần lớn biên EBIT kỷ lục ~80%; rủi ro đảo chiều chu kỳ cực lớn nếu CapEx chững lại."),
        "usd_surge": (2, "Xuất khẩu bộ nhớ tính bằng USD trong khi chi phí sản xuất lõi tại Hàn Quốc bằng KRW."),
    },
    "avgo": {
        "trade_war_tariffs": (-2, "70,8% doanh thu xuất hóa đơn qua APAC/chuỗi đóng gói khiến công ty nhạy cảm với S. 6088 (quy định kiểm tra định vị Chip Security và RASA cho cụm XPU/networking).", "Khách hàng cốt lõi AI XPU phần lớn là hyperscalers Mỹ nên tác động trực tiếp thấp hơn nhóm bán GPU sang TQ."),
        "ai_capex_slowdown": (-3, "Định giá hiện tại đặt cược vào doanh thu AI XPU/Networking ($58B FY26 -> $115B FY27)."),
    },
    "intc": {
        "trade_war_tariffs": (2, "S. 6088 (331-0) củng cố mạnh mệnh lệnh chủ quyền bán dẫn Mỹ, giúp Intel Foundry 18A/14A trở thành lựa chọn chiến lược không thể thiếu cho khách hàng quốc phòng và Big Tech Mỹ.", "Rủi ro trả đũa ngược lại từ Trung Quốc đối với doanh số CPU PC/máy chủ và chi phí thực thi foundry cao vẫn hiện hữu."),
        "us_elections_policy": (-1, "Phụ thuộc vào cấu trúc giải ngân CHIPS Act và cổ phần không biểu quyết 9,9% của Chính phủ Mỹ."),
    },
    "lrcx": {
        "trade_war_tariffs": (-3, "MATCH Act trong S. 6088 (21/12/2026) không chỉ siết máy mới mà còn đánh thẳng vào dịch vụ bảo trì, phụ tùng và cập nhật phần mềm (CSBG) tại fab Trung Quốc hạn chế, cùng hạn chót 150 ngày ép đồng minh. Trung Quốc chiếm 35% DT Q1 FY27.", "Tăng trưởng DRAM/HBM/GAA ngoài TQ và lợi thế công nghệ 3-5 năm trên AMEC/NAURA giúp bù một phần trong trung hạn."),
    },
    "amat": {
        "trade_war_tariffs": (-3, "Chịu tác động kép từ MATCH Act (S. 6088) nhắm vào máy lắng đọng/PVD/CVD mới lẫn mảng dịch vụ định kỳ AGS tại các fab TQ (SMIC/CXMT/YMTC) và rủi ro trả đũa khoáng sản 27/01/2027.", "Độ phủ danh mục rộng ở Mỹ/Đài Loan/Hàn Quốc và chu kỳ GAA/HBM toàn cầu giúp giữ nền lợi nhuận tốt hơn đỉnh chu kỳ cũ."),
    },
    "amd": {
        "trade_war_tariffs": (-2, "Điều khoản AI OVERWATCH trong S. 6088 khóa giấy phép bắt buộc với GPU AI Instinct tới TQ/HK/Macau, cộng chi phí tuân thủ định vị Chip Security (1 năm) và phạt 4x.", "Phụ thuộc doanh thu data center Trung Quốc thấp hơn NVIDIA so với đỉnh cũ; thị phần MI-series ở hyperscaler Mỹ bù đắp tốt."),
    },
    "qcom": {
        "trade_war_tariffs": (-3, "Phơi nhiễm rất lớn với OEM smartphone Trung Quốc và nguy cơ Bắc Kinh trả đũa sau S. 6088 (đẩy nhanh thay thế bằng Kirin nội địa) kèm rủi ro thuế quan IEEPA/232.", "Đa dạng hóa sang ô tô (Snapdragon Digital Chassis) và IoT tại phương Tây giúp giảm dần rủi ro tập trung."),
    },
    "mrvl": {
        "trade_war_tariffs": (-2, "Chuỗi thiết kế ASIC tùy chỉnh và quang học tốc độ cao tại APAC nhạy cảm với Chip Security (kiểm tra chuyển hướng ĐNÁ/TQ) và RASA trong S. 6088.", "Doanh thu AI tăng trưởng mạnh chủ yếu đến từ các hyperscalers Mỹ."),
    },
    "dell": {
        "trade_war_tariffs": (-2, "Máy chủ AI lắp ráp xuyên biên giới chịu trực tiếp chi phí kiểm toán định vị Chip Security (1 năm) tại ĐNÁ/Mỹ Latinh/Trung Đông và thuế quan linh kiện IEEPA/232.", "Năng lực chuỗi cung ứng linh hoạt tại Mỹ/Mexico giúp giữ thị phần khách hàng doanh nghiệp phương Tây."),
    },
    "msft": {
        "trade_war_tariffs": (-1, "Điều khoản RASA (ban hành quy định trong 60 ngày) của S. 6088 tăng yêu cầu KYC và giấy phép khi khách hàng nước ngoài thuê năng lực tính toán AI trên Azure.", "Tác động tài chính trực tiếp khiêm tốn nhờ tệp khách hàng doanh nghiệp Mỹ/EU chiếm đa số."),
    },
    "orcl": {
        "trade_war_tariffs": (-1, "RASA (60 ngày) và Chip Security (1 năm) trong S. 6088 siết việc cho thuê từ xa các cụm GPU OCI đặt tại trung tâm dữ liệu nước ngoài.", "Phần lớn hợp đồng đám mây OCI AI tập trung ở khách hàng Mỹ và chính phủ đồng minh."),
    },
    "crwv": {
        "trade_war_tariffs": (-1, "Là neocloud chuyên thuê/vận hành GPU, CoreWeave chịu yêu cầu KYC và kiểm toán định vị RASA/Chip Security mới của S. 6088 (phạt dân sự tăng 4x).", "Cơ sở khách hàng AI chủ yếu đặt tại Mỹ nên rủi ro đứt gãy doanh thu trực tiếp bị giới hạn."),
    },
    "nbis": {
        "trade_war_tariffs": (-1, "Vận hành hạ tầng GPU AI ngoài Mỹ chịu giám sát gắt gao từ quy định RASA (60 ngày) và Chip Security (1 năm) để ngăn truy cập từ xa của thực thể bị hạn chế.", "Chiến lược tập trung thị trường EU và Mỹ giúp giảm bớt phơi nhiễm trực tiếp tới Trung Quốc."),
    },
    "meta": {
        "trade_war_tariffs": (-1, "Căng thẳng thương chiến Mỹ-Trung hậu S. 6088 làm chậm chi tiêu quảng cáo xuyên biên giới của các nền tảng TMĐT Trung Quốc và tăng tuân thủ cụm AI quốc tế.", "Mảng quảng cáo nội địa Bắc Mỹ/Châu Âu và sức mạnh nhắm mục tiêu AI Advantage giữ biên lợi nhuận cao."),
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
        "cuba_caribbean_crisis": (3, "Máy bay F-35 Lightning II (LMT) trực tiếp thực hiện vụ không kích 32 đạn dẫn đường tại Cảng Havana ngày 28/12/2026, thúc đẩy sức cầu phòng thủ và bổ sung đạn dược.", "Số lượng 32 quả đạn trong một đợt không kích nhỏ về mặt doanh thu tuyệt đối; tác động chủ yếu nằm ở tâm lý sẵn sàng chiến đấu và ngân sách."),
    },
    "rtx": {
        "cuba_caribbean_crisis": (2, "Căng thẳng Mỹ-Cuba 28/12/2026 nâng kỳ vọng nhu cầu bổ sung tên lửa/đạn dẫn đường chính xác và hệ thống radar/cảm biến SOUTHCOM.", "Mảng hàng không dân dụng (Collins/Pratt & Whitney) có thể chịu áp lực gián tiếp nếu đường bay Caribe và giá dầu biến động mạnh."),
    },
    "gd": {
        "cuba_caribbean_crisis": (2, "Hoạt động quân sự tại Cảng Havana (28/12/2026) củng cố ưu tiên sẵn sàng hải quân và đạn dược của Lầu Năm Góc.", "Nếu Quốc hội Mỹ siết quyền chiến tranh (AUMF) và xung đột chấm dứt nhanh, phần bù ngắn hạn sẽ thu hẹp."),
    },
    "pltr": {
        "cuba_caribbean_crisis": (2, "Chiến dịch không kích chính xác của SOUTHCOM ngày 28/12/2026 nhấn mạnh giá trị của phần mềm tình báo/tác chiến AI (Maven/AIP) trong quân đội Mỹ.", "Quy mô hợp đồng mới phụ thuộc vào việc xung đột chỉ là đòn răn đe đơn lẻ hay kéo dài."),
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
        "cuba_caribbean_crisis": (-3, "Chịu tác động trực diện nhất ngày 28/12/2026: FAA tạm đóng không phận Cuba buộc AAL hủy hàng chục chuyến bay từ hub Miami, cộng rủi ro dầu nhích tăng trên nền đòn bẩy nợ ~$37,2B.", "Nếu FAA sớm mở lại không phận và không có leo thang tiếp theo, gián đoạn sẽ mang tính ngắn hạn."),
    },
    "dal": {
        "inflation_oil_shock": (-2, "Cú sốc dầu đã làm lãi ròng Q3 giảm -47% YoY dù sở hữu nhà máy lọc dầu Trainer hỗ trợ một phần."),
        "credit_recession": (-2, "Chi tiêu thẻ Amex và vé hạng thương gia có thể chậm lại nếu doanh nghiệp cắt ngân sách công tác."),
        "cuba_caribbean_crisis": (-2, "Chịu áp lực đóng không phận Cuba, gián đoạn tuyến bay Caribe/Florida và phần bù giá nhiên liệu bay tăng nhẹ sau vụ không kích 28/12/2026.", "Phơi nhiễm hub Miami của Delta thấp hơn American Airlines và nhà máy lọc dầu Trainer hỗ trợ một phần chi phí."),
    },
    "ual": {
        "cuba_caribbean_crisis": (-2, "Đóng không phận Cuba ngày 28/12/2026 ảnh hưởng tuyến bay Caribe và làm tăng nhẹ lo ngại giá jet fuel.", "Mạng lưới bay quốc tế xuyên Đại Tây Dương/Thái Bình Dương rộng giúp phân tán tác động khu vực Caribe."),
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
        "cuba_caribbean_crisis": (1, "Dầu thô nhích tăng theo phần bù rủi ro Caribe/Vịnh Mexico và chi phí vận tải/bảo hiểm tàu sau vụ không kích Havana 28/12/2026.", "Cơ bản không lớn: Cuba là nước nhập dầu và chỉ sản xuất ~40.000 thùng/ngày nên giá dầu khó bứt mạnh nếu xung đột không lan rộng."),
    },
    "cvx": {
        "inflation_oil_shock": (3, "4M boe/d sản lượng Permian/TCO/Guyana chuyển hóa giá dầu cao thẳng thành FCF và buyback."),
        "geopolitics_nato": (2, "Hưởng lợi phần bù địa chính trị năng lượng dù cần theo dõi rủi ro tại Kazakhstan/Venezuela."),
        "cuba_caribbean_crisis": (1, "Hưởng lợi nhẹ từ phần bù rủi ro dầu Vịnh Mexico/Caribe sau vụ không kích 28/12/2026.", "Cuba chỉ sản xuất ~40.000 thùng/ngày; đồng thời cần theo dõi tác động lan truyền từ hoạt động của Mỹ tại Venezuela tới khu vực."),
    },
    "cop": {
        "cuba_caribbean_crisis": (1, "Giá dầu nhích lên nhờ phí rủi ro địa chính trị Caribe/Vịnh Mexico hỗ trợ nhẹ FCF thượng nguồn.", "Tác động cung dầu toàn cầu rất nhỏ vì Cuba chỉ khai thác ~40.000 thùng/ngày."),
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
        "cuba_caribbean_crisis": (1, "Vàng nhận lực mua trú ẩn an toàn sau vụ không kích Havana 28/12/2026.", "Phản ứng diễn ra trong thanh khoản nghỉ lễ mỏng; đà tăng dễ dịu lại nếu tình hình sớm hạ nhiệt."),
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
        "cuba_caribbean_crisis": (-3, "Nhóm du thuyền (RCL, Carnival, NCL) giảm ngay 2%-3% ngày 28/12/2026 do lo ngại xung đột Mỹ-Cuba ảnh hưởng tuyến hành trình Caribe mùa đông cao điểm, tâm lý khách và phí bảo hiểm hàng hải.", "Dù tàu Mỹ vốn không cập cảng Cuba, tâm lý e ngại toàn vùng Caribe vẫn là rủi ro lớn nếu không kích kéo dài."),
    },
    "bkng": {
        "cuba_caribbean_crisis": (-1, "Tâm lý thận trọng ngắn hạn với đặt phòng du lịch khu vực Caribe và Mexico sau vụ không kích 28/12/2026.", "Phần lớn doanh thu của Booking đến từ Châu Âu và Mỹ nên khách có thể chuyển điểm đến thay vì hủy toàn bộ."),
    },
    "abnb": {
        "cuba_caribbean_crisis": (-1, "Gián đoạn tâm lý du lịch mùa đông vùng Caribe/Florida sau sự kiện 28/12/2026.", "Tệp lưu trú nội địa Mỹ và toàn cầu đa dạng giúp hạn chế tác động ròng."),
    },
    "b": {
        "fed_cut": (2, "Lãi suất thực thấp hỗ trợ giá vàng >$4.000/oz và giảm chi phí vốn cho dự án đồng Lumwana."),
        "inflation_oil_shock": (2, "Vàng đóng vai trò phòng vệ lạm phát truyền thống."),
        "geopolitics_nato": (2, "Căng thẳng địa chính trị hỗ trợ vàng dù Barrick cần quản trị rủi ro hoạt động tại Mali/Zambia."),
        "cuba_caribbean_crisis": (1, "Lực mua vàng trú ẩn an toàn sau căng thẳng Mỹ-Cuba 28/12/2026.", "Biến động ngắn hạn trong kỳ nghỉ lễ cuối năm có thể đảo chiều nếu đối thoại hòa giải sớm mở ra."),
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


def default_caveat_for(st, sc_id, s_val):
    cat = st.get("category") or ""
    reg = infer_region(st)
    if sc_id == "fed_hike":
        if s_val > 0:
            return "Lợi thế sẽ đảo chiều nếu đường cong lợi suất đảo ngược kéo dài (deposit beta tăng) hoặc lãi neo cao gây suy thoái và nén bội số P/E."
        if s_val < 0:
            return "Nếu doanh nghiệp giữ tiền mặt dồi dào hoặc khóa lãi suất nợ cố định dài hạn, áp lực tài chính ngắn hạn sẽ nhẹ hơn dự báo."
        return f"Dù cân bằng ban đầu ở {reg}, biến động chi phí vốn và dòng tiền ngành {cat} có thể đảo chiều nếu lãi thực giữ cao nhiều quý."
    if sc_id == "fed_cut":
        if s_val > 0:
            return "Lợi ích WACC giảm chỉ phát huy trong kịch bản Hạ cánh mềm; nếu Fed cắt lãi vì suy thoái sâu, sụt giảm nhu cầu sẽ lấn át."
        if s_val < 0:
            return "Hoạt động phát hành vốn, giao dịch thị trường hoặc chất lượng tín dụng thường cải thiện, giúp bù đắp một phần biên lãi giảm."
        return "Tác động 2 chiều giữa biên lãi ròng thu hẹp và phục hồi khối lượng tín dụng/định giá tài sản sẽ quyết định hướng đi cổ phiếu."
    if sc_id == "trade_war_tariffs":
        if s_val > 0:
            return "Rủi ro bị miễn trừ thuế song phương bất ngờ hoặc đối tác nước ngoài trả đũa trực tiếp vào hàng xuất khẩu/nhân hiệu Mỹ."
        return "Doanh nghiệp đầu ngành có sức mua áp đảo hoặc chuỗi cung ứng đa quốc gia linh hoạt có thể chuyển dịch nguồn cung để giảm sốc biên."
    if sc_id == "us_elections_policy":
        return "Quốc hội Mỹ chia rẽ (Gridlock) hoặc quá trình tố tụng/lập pháp kéo dài nhiều năm thường làm dịu các kịch bản chính sách cực đoan."
    if sc_id == "inflation_oil_shock":
        if s_val > 0:
            return "Nếu giá dầu/hàng hóa vượt ngưỡng phá hủy cầu (> $120-$140/bbl) hoặc chịu thuế lợi nhuận bất thường, đà tăng sẽ đảo chiều nhanh."
        return "Doanh nghiệp có hợp đồng phòng hộ nguyên liệu/nhiên liệu dài hạn hoặc quyền chuyển giá mạnh sẽ chống chịu tốt hơn bình quân ngành."
    if sc_id == "geopolitics_nato":
        return "Thỏa thuận ngừng bắn bất ngờ có thể gây chốt lời ngắn hạn ở nhóm hưởng lợi, trong khi nút thắt chuỗi cung ứng làm chậm tốc độ ghi nhận doanh thu."
    if sc_id == "ai_capex_slowdown":
        return "Cạnh tranh AI mang tính bắt buộc khiến Hyperscalers khó cắt CapEx đồng loạt, và chi phí suy luận rẻ kích thích phần mềm ứng dụng tăng tốc."
    if sc_id == "credit_recession":
        return "Các biện pháp nới lỏng tài khóa và tiền tệ phản chu kỳ của NHTW có thể giúp cổ phiếu chu kỳ tạo đáy sớm hơn số liệu kinh tế thực."
    if sc_id == "usd_surge":
        return "Hợp đồng phòng hộ tỷ giá (FX hedging) làm chậm hiệu ứng thực tế 2-4 quý và có thể phát sinh lỗ/lãi định giá lại phái sinh ngắn hạn."
    if sc_id == "crypto_policy":
        return "Biến động thanh khoản M2 toàn cầu và cạnh tranh nén phí giao dịch (fee compression) thường chi phối mạnh không kém khung pháp lý."
    if sc_id == "cuba_caribbean_crisis":
        if s_val > 0:
            return "Nếu Quốc hội Mỹ siết AUMF hoặc trung gian hòa giải Mexico/CARICOM sớm hạ nhiệt xung đột, phần bù địa chính trị sẽ thu hẹp nhanh."
        if s_val < 0:
            return "Nếu FAA nhanh chóng mở lại không phận Cuba và xung đột giới hạn ở 1 đợt không kích, tác động thực tế lên cả năm sẽ mang tính ngắn hạn."
        return "Cuba chỉ chiếm tỷ trọng rất nhỏ trong thương mại toàn cầu; rủi ro chính nằm ở kịch bản leo thang bất ngờ lan rộng sang vùng Caribe/Vịnh Mexico."
    return "Cần theo dõi số liệu biên lợi nhuận và dòng tiền thực tế hàng quý để kiểm chứng mức độ truyền dẫn."


def default_score_and_reason(st, sc_id, raw, res, orig_m):
    slug = st["slug"]
    cat = st.get("category") or ""
    sub = (st.get("sub_sector") or "").lower()
    cur = st.get("currency") or "USD"
    reg = infer_region(st)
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
    is_us = (reg == "Mỹ (US)")
    is_eu = (reg == "Châu Âu & Bắc Âu")
    is_gold = slug in ("nem", "b", "lug", "msa")
    is_copper_steel = slug in ("fcx", "lumi", "bol", "nue", "ssabb", "mp", "uamy")
    is_insurer = slug in ("oscr", "unh", "elv", "ci", "hum", "cnc", "cvs")
    is_pharma = (cat == "Y tế & Dược phẩm") and not is_insurer
    is_bank = (cat == "Tài chính & Ngân hàng") and slug not in ("v", "ma", "crcl", "coin", "hood", "sofi", "etor", "klar", "avanz")
    is_fintech_rate = slug in ("crcl", "coin", "hood", "etor", "avanz")
    is_fintech_credit = slug in ("klar", "sofi", "axp")
    is_cyber = (cat == "An ninh mạng")
    is_invest = (cat == "Các Công ty Đầu tư")
    is_telecom = (cat == "Viễn thông")

    # 1. fed_hike
    if sc_id == "fed_hike":
        if is_telecom:
            if slug == "ericb":
                return 0, "Vị thế tiền mặt ròng (+13,45B SEK) giúp Ericsson ít chịu chi phí lãi vay, nhưng nhà mạng toàn cầu thường giãn chi tiêu CapEx 5G khi lãi suất cao.", "Doanh thu bản quyền IPR (~13,5B SEK/năm) và hợp đồng dài hạn tại Mỹ bù đắp một phần nhịp chậm của phần cứng mạng RAN."
            if slug == "gsat":
                return 0, "Thị giá Globalstar đang neo chặt theo thỏa thuận mua lại $90/cp của Amazon ($11,57B) thay vì biến động lãi suất ngắn hạn.", "Nếu thương vụ kéo dài sang năm 2027 trong môi trường lãi suất cao, chênh lệch chiết khấu thời gian (arbitrage spread) có thể nới nhẹ."
            return -1, "Các nhà mạng cổ tức và đòn bẩy nợ lớn (VZ, TMUS, TEL, TEL2b, TELIA) chịu áp lực chi phí tái tài trợ nợ và cạnh tranh từ lợi suất trái phiếu Kho bạc.", "Dòng tiền thuê bao di động/băng rộng trả sau định kỳ và tỷ lệ rời mạng (churn) thấp giúp bảo vệ khả năng trả cổ tức 4%-7%."
        if is_invest:
            if slug == "brkb":
                return 2, "Kho tiền mặt & T-bills kỷ lục (>$300B) của Berkshire hưởng lợi trực tiếp khi lãi suất ngắn hạn Mỹ neo cao, nâng thu nhập lãi bảo hiểm/kho bạc.", "Bù lại, các mảng nhạy lãi suất như BNSF, xây dựng nhà ở (Clayton Homes) và giá trị thị trường danh mục cổ phiếu có thể chậm nhịp."
            if slug == "9984":
                return -2, "Đòn bẩy nợ vay lớn và danh mục công nghệ/AI tăng trưởng cao (Arm, Vision Fund, OpenAI) chịu áp lực chiết khấu mạnh khi lãi suất USD neo cao.", "Mức chiết khấu NAV rộng và khả năng thu xếp tài trợ bằng tài sản thế chấp Arm giúp giảm rủi ro thanh khoản trực diện."
            if slug == "bn":
                return -1, "Tài sản thực (bất động sản, hạ tầng) và định giá đòn bẩy nợ tại các quỹ thành viên nhạy cảm với chi phí vốn USD tăng.", "Quỹ tín dụng Oaktree và mảng bảo hiểm nhân thọ (Wealth Solutions) hưởng lợi từ lợi suất đầu tư cao hơn."
            return -1, "Mặt bằng chiết khấu WACC toàn cầu tăng nhẹ kìm hãm bội số các công ty con công nghệ/tăng trưởng trong danh mục (PRX, INVEb, INDUc).", "Bảng cân đối siêu khỏe (INVEb/INDUc đòn bẩy 1%-2%, PRX tiền mặt lớn) giúp tận dụng cơ hội mua tài sản rẻ."
        if is_cyber:
            if slug in ("chkp", "ftnt", "panw"):
                return -1, "Doanh thu phần mềm bảo mật định kỳ và đệm tiền mặt lớn giúp chống chịu, nhưng mặt bằng WACC cao kìm hãm bội số ngành.", "Các hợp đồng đa năm kèm nền tảng dòng tiền tự do FCF 30%+ giúp bảo vệ giá trị hơn mặt bằng chung nhóm SaaS."
            if slug == "akam":
                return 0, "Định giá thấp hơn mặt bằng SaaS tăng trưởng cao giúp AKAM cân bằng giữa lãi suất neo cao và nợ chuyển đổi.", "Chi phí CapEx hạ tầng điện toán đám mây Linode và tăng trưởng chậm của mảng CDN truyền thống cần theo dõi sát."
            return -2, "Định giá tăng trưởng cao (CRWD, NET, ZS, S, OKTA) hoặc đòn bẩy nợ lớn hậu M&A (GEN) chịu áp lực nén bội số khi WACC tăng.", "Chi tiêu an ninh mạng mang tính bắt buộc giúp giữ tốc độ tăng ARR/cRPO, bù đắp một phần tác động chiết khấu lãi suất."
        if is_bank and is_us:
            return 2, "Ngân hàng Mỹ hưởng lợi trực tiếp khi cho vay thả nổi định giá lại theo SOFR/Prime trên nền tiền gửi CASA chi phí thấp.", "Rủi ro đảo chiều nếu đường cong lợi suất đảo ngược kéo dài (deposit beta tăng), lỗ sổ sách trái phiếu HTM phình to hoặc nợ xấu thẻ/CRE bùng phát."
        if is_bank and is_eu:
            return 0, "Ngân hàng Châu Âu/Bắc Âu vận hành theo lãi suất ECB/Riksbank/DKK nên KHÔNG hưởng lợi trực tiếp từ Fed tăng lãi.", "Truyền dẫn gián tiếp làm đắt chi phí funding USD và khiến khách hàng vay thế chấp/CRE thả nổi Bắc Âu chịu áp lực trả nợ."
        if is_fintech_rate:
            return 1, "Thu nhập lãi từ tiền mặt khách hàng/dự trữ tăng lên, dù khối lượng giao dịch tài sản rủi ro có thể hạ nhiệt.", "Rủi ro khách hàng rút tiền nhàn rỗi chuyển sang MMF/trái phiếu Kho bạc làm co hẹp tài sản sinh lãi."
        if is_insurer:
            return 1, "Danh mục đầu tư float bảo hiểm hưởng lợi lợi suất trái phiếu ngắn hạn cao hơn.", "Chi phí y tế lạm phát dai dẳng hoặc giảm định giá danh mục trái phiếu dài hạn có thể bù trừ phần thu nhập tài chính."
        if is_fintech_credit:
            return -2, "Chi phí vốn huy động tăng và áp lực nợ xấu người tiêu dùng bào mòn biên lợi nhuận.", "Nếu tỷ lệ thất nghiệp vẫn thấp và tăng trưởng thu nhập bù kịp, chất lượng danh mục cho vay có thể giữ tốt hơn dự kiến."
        if cat == "Hàng không" or high_debt:
            return -2, "Chi phí lãi vay tăng trên đòn bẩy nợ lớn và áp lực chiết khấu dòng tiền tương lai.", "Doanh nghiệp đã khóa lãi nợ dài hạn cố định với kỳ hạn đáo hạn xa chịu tác động chậm hơn."
        if loss_making or (pe_f and pe_f > 32) or cat in ("Phần mềm & Nền tảng", "Công nghệ & AI"):
            if net_cash_pos and (ebit_m or 0) > 0.25:
                return 0, "Đệm tiền mặt ròng và biên lợi nhuận cao cân bằng áp lực chiết khấu WACC khi lãi suất neo cao.", "Mức định giá P/E cao vẫn nhạy cảm nếu tăng trưởng lợi nhuận chậm lại trong môi trường chi phí vốn đắt đỏ."
            return -2, "WACC tăng nén mạnh bội số định giá cổ phiếu tăng trưởng/kỳ hạn dài hoặc chưa tạo FCF dồi dào.", "Tốc độ tăng trưởng doanh thu/ARR vượt kỳ vọng vẫn có thể bảo vệ định giá bất chấp WACC cao."
        if net_cash_pos:
            return 1, "Bảng cân đối tiền mặt ròng dương giúp thu lãi tiền gửi thay vì chịu gánh nặng chi phí vay.", "Tác động tích cực từ tiền mặt thường nhỏ hơn tác động cầu suy giảm nếu kinh tế chậm lại vì lãi cao."
        return 0, "Tác động trung tính: chi phí vốn tăng nhẹ được cân bằng bởi sức mạnh dòng tiền lõi.", "Cần theo dõi chi phí đảo nợ trong 12-24 tháng tới nếu mặt bằng lãi cao kéo dài."

    # 2. fed_cut
    if sc_id == "fed_cut":
        if is_telecom:
            if slug == "ericb":
                return 1, "Lãi suất hạ nhiệt giúp các nhà mạng (AT&T, Verizon, Châu Âu) giải ngân CapEx nâng cấp mạng 5G/OpenRAN thuận lợi hơn.", "Động lực tăng trưởng RAN toàn cầu vẫn phụ thuộc lớn vào chu kỳ công nghệ 5G-Advanced và áp lực giá linh kiện năm 2027."
            if slug == "gsat":
                return 0, "Giá cổ phiếu bị giới hạn trần quanh mức giá thâu tóm $90,00 của Amazon nên ít biến động theo nhịp cắt lãi suất.", "Phần tùy chọn nhận 0,3210 cổ phiếu AMZN (trần $90) giúp tăng tính ổn định nếu thị trường công nghệ phục hồi."
            return 2, "Chi phí lãi vay trên khối nợ hạ tầng giảm rõ rệt đồng thời nâng sức hấp dẫn tương đối của cổ tức tiền mặt 4,1%-7,25% (VZ, TMUS, TEL, TEL2b, TELIA).", "Cạnh tranh khuyến mãi giữa các nhà mạng hoặc áp lực chi tiêu phổ tần vẫn có thể giữ CapEx ở mức cao nếu chu kỳ công nghệ mới tăng tốc."
        if is_invest:
            if slug == "brkb":
                return 0, "Thu nhập lãi từ kho T-bills khổng lồ giảm dần khi Fed hạ lãi, nhưng định giá danh mục cổ phiếu niêm yết và mảng công nghiệp/nhà ở phục hồi bù đắp.", "Lợi thế tiền mặt chờ săn thương vụ thâu tóm (elephants) vẫn giữ nguyên giá trị nếu kinh tế hạ cánh mềm."
            if slug in ("bn", "9984", "prx"):
                return 2, "Chi phí vốn giảm kích hoạt tái định giá tài sản thực/bất động sản (BN), danh mục công nghệ/AI (9984, PRX) và thu hẹp chiết khấu NAV.", "Nếu Fed cắt lãi vì suy thoái sâu, thu nhập phí hoạt động/thuê văn phòng và kết quả đầu tư mạo hiểm vẫn chịu áp lực."
            return 1, "Nới lỏng tiền tệ toàn cầu hỗ trợ định giá cụm cổ phiếu công nghiệp đầu ngành Bắc Âu (Atlas Copco, ABB, Volvo, Sandvik) trong danh mục INVEb/INDUc.", "Tỷ lệ chiết khấu NAV của các công ty đầu tư Thụy Điển phụ thuộc thêm vào lãi suất Riksbank và tâm lý dòng vốn châu Âu."
        if is_cyber:
            if slug in ("panw", "crwd", "net", "zs", "s", "okta", "gen"):
                return 2, "Chiết khấu WACC hạ nhiệt hỗ trợ nới rộng bội số EV/Sales cho nhóm SaaS an ninh mạng tăng trưởng cao và giảm chi phí lãi vay của GEN.", "Nếu Fed cắt lãi do suy thoái sâu khiến doanh nghiệp trì hoãn mở rộng ghế (seat), tăng trưởng billings ngắn hạn có thể chậm nhịp."
            return 1, "Mặt bằng lãi suất giảm hỗ trợ định giá tương đối cho nhóm an ninh mạng tạo tiền mặt (FTNT, CHKP) và hạ chi phí tái cấp vốn AKAM.", "Nhóm định giá giá trị ít nhạy với độ co giãn WACC hơn các mã cloud thuần tăng trưởng >25%/năm."
        if is_bank and is_us:
            return -1, "Lãi suất điều hành Mỹ giảm gây áp lực thu hẹp dần biên lãi ròng (NIM) của ngân hàng truyền thống.", "Hạ lãi trong kịch bản Hạ cánh mềm giải tỏa lỗ sổ sách trái phiếu HTM, kích hoạt IB/M&A và giảm nợ xấu."
        if is_bank and is_eu:
            return 0, "Fed hạ lãi không quyết định trực tiếp lãi ECB/Riksbank, dù tạo dư địa cho NHTW Châu Âu nới lỏng theo.", "Nếu Bắc Âu hạ lãi, NIM thả nổi bị nén nhanh nhưng rủi ro vỡ nợ bất động sản thương mại (CRE) được giải tỏa rõ rệt."
        if is_fintech_rate:
            return -1, "Giảm thu nhập lãi tiền mặt ký quỹ/dự trữ, dù thanh khoản thị trường chứng khoán/crypto thường sôi động hơn.", "Khối lượng giao dịch và dòng tiền ký quỹ tăng mạnh có thể bù đắp hoàn toàn phần NII bị mất."
        if is_fintech_credit or slug in ("hd", "tsla", "gm", "f"):
            return 2, "Giảm chi phí vốn vay tiêu dùng, thẻ, mua nhà/ô tô và hỗ trợ chất lượng tín dụng.", "Chỉ tích cực trọn vẹn nếu hạ lãi do lạm phát hạ nhiệt (hạ cánh mềm), không phải vì suy thoái mất việc làm."
        if is_gold:
            return 2, "Lãi suất thực giảm làm giảm chi phí cơ hội nắm giữ vàng, thường đẩy giá vàng bứt phá.", "Nếu Fed cắt lãi kèm tăng trưởng mạnh khiến lợi suất 10Y bật tăng lại, đà tăng giá vàng có thể giằng co."
        if cat in ("Công nghệ & AI", "Phần mềm & Nền tảng", "Bán dẫn & Phần cứng") or high_debt:
            return 2, "Hạ lãi suất chiết khấu WACC giúp nới rộng bội số P/E mục tiêu và giảm áp lực chi phí nợ.", "Độ nhạy WACC giảm hiệu quả nếu lợi suất trái phiếu 10Y không giảm tương ứng hoặc kinh tế suy thoái."
        if cat == "Hàng không" or cat == "Tiêu dùng & Bán lẻ":
            return 1, "Kích thích chi tiêu tiêu dùng, du lịch và hạ chi phí tái cấp vốn đội bay/cửa hàng.", "Nếu nguyên nhân hạ lãi là cầu tiêu dùng suy yếu đột ngột, doanh số sẽ chậm lại trước khi lãi thấp phát huy tác dụng."
        return 1, "Mặt bằng chi phí vốn nới lỏng hỗ trợ mở rộng định giá tương đối của tài sản cổ phiếu.", "Cần phân biệt giữa nới lỏng phòng ngừa và nới lỏng khẩn cấp khi chu kỳ lợi nhuận đảo chiều."

    # 3. trade_war_tariffs
    if sc_id == "trade_war_tariffs":
        if is_telecom:
            if slug == "ericb":
                return -1, "Chuỗi cung ứng thiết bị viễn thông và linh kiện bán dẫn xuyên biên giới chịu rủi ro thuế quan và chi phí linh kiện tăng bước vào năm 2027.", "Bù lại, Ericsson hưởng lợi trực diện từ chính sách loại bỏ thiết bị mạng Trung Quốc (Huawei/ZTE) tại Mỹ và Châu Âu."
            return 0, "Dịch vụ viễn thông di động, băng rộng nội địa và kết nối vệ tinh gần như miễn nhiễm trực tiếp trước thuế quan hàng hóa.", "Nếu thương chiến kéo dài đẩy chi phí thiết bị mạng (smartphone, router) tăng, người dùng có thể kéo dài chu kỳ nâng cấp máy."
        if is_cyber:
            if slug in ("ftnt", "panw"):
                return 0, "Doanh thu thuê bao SaaS miễn nhiễm thuế quan hàng hóa và căng thẳng địa chính trị thúc đẩy phòng thủ mạng, bù đắp rủi ro thuế nhập khẩu phần cứng firewall.", "Nếu chuỗi cung ứng thiết bị mạng tại Đài Loan/Đông Nam Á chịu thuế đối ứng nặng, biên gộp mảng Product phần cứng có thể co nhẹ."
            return 1, "Phần mềm an ninh mạng đám mây gần như miễn nhiễm thuế quan vật lý, đồng thời xung đột thương mại làm gia tăng các cuộc tấn công mạng bảo hộ/gián điệp.", "Khách hàng đa quốc gia thắt chặt CapEx nếu thương chiến kéo dài vẫn có thể kéo dài chu kỳ duyệt hợp đồng mới."
        if slug in ("fslr", "nue", "mp", "uamy"):
            return 3, "Hưởng lợi trực diện hàng rào thuế quan bảo hộ sản xuất nội địa Mỹ và chuỗi cung ứng đồng minh.", "Rủi ro đàm phán miễn trừ thuế đột ngột hoặc đối tác trả đũa vào các mảng xuất khẩu khác."
        if cat == "Bán dẫn & Phần cứng":
            return -2, "Phơi nhiễm nặng với kiểm soát xuất khẩu sang Trung Quốc và thuế quan lên chuỗi cung ứng bán dẫn Á-Mỹ.", "Cầu AI nội địa Mỹ/phương Tây và trợ cấp chuyển dịch chuỗi cung ứng vẫn có thể bù đắp một phần công suất."
        if cat in ("Công nghiệp & Ô tô",) and slug in ("gm", "f", "volvb", "ba", "air", "tsla"):
            return -2, "Thuế nhập khẩu linh kiện/xe và nguy cơ trả đũa thương mại làm tăng giá vốn và gián đoạn chuỗi cung ứng.", "Năng lực sản xuất sẵn có bên trong thị trường Mỹ hoặc Châu Âu giúp giảm bớt tác động hơn đối thủ thuần nhập khẩu."
        if cat == "Tiêu dùng & Bán lẻ" and slug in ("lulu", "anf", "clasb", "aapl"):
            return -2, "Chuỗi gia công châu Á chịu trực tiếp thuế nhập khẩu IEEPA/301 làm ép biên gộp nếu khó tăng giá bán.", "Các thương hiệu mạnh có thể chuyển dần nhà máy sang Việt Nam/Ấn Độ/Mexico và thương lượng chia sẻ giá với nhà cung cấp."
        if cat == "Quốc phòng & An ninh":
            return 1, "Căng thẳng chiến lược thúc đẩy nội địa hóa chuỗi cung ứng quốc phòng, ít phụ thuộc thị trường Trung Quốc.", "Chi phí linh kiện điện tử hoặc kim loại hiếm đặc chủng toàn cầu vẫn có nguy cơ đội giá và kéo dài thời gian giao hàng."
        if is_insurer or is_bank:
            return 1, "Hoạt động dịch vụ tài chính/y tế nội địa gần như miễn nhiễm trực tiếp trước thuế quan hàng hóa.", "Tác động gián tiếp xảy ra nếu thuế quan đẩy lạm phát quay lại hoặc kéo tăng trưởng tín dụng khách hàng doanh nghiệp chậm lại."
        return 0, "Tác động gián tiếp không đáng kể so với nhóm sản xuất xuất nhập khẩu xuyên biên giới.", "Thuế quan quy mô lớn vẫn có thể gây lạm phát chi phí đầu vào gián tiếp trên toàn nền kinh tế."

    # 4. us_elections_policy
    if sc_id == "us_elections_policy":
        if is_cyber:
            if slug == "gen":
                return 0, "Bảo mật người tiêu dùng (Norton/Avast/MoneyLion) ít phụ thuộc trực tiếp vào ngân sách an ninh liên bang Mỹ.", "Quy định bảo vệ dữ liệu và quản lý fintech tiêu dùng tại Mỹ/EU có thể tác động tới mảng dịch vụ tài chính bổ sung."
            return 1, "Bất kể đảng nào kiểm soát Quốc hội, quy định bảo mật liên bang (CISA, FedRAMP, Zero Trust, báo cáo sự cố SEC) tiếp tục hỗ trợ cầu doanh nghiệp/chính phủ.", "Rủi ro đóng cửa chính phủ (shutdown) hoặc tái phân bổ ngân sách DOGE có thể làm chậm tiến độ giải ngân hợp đồng liên bang ngắn hạn."
        if is_insurer:
            return -2, "Nhạy cảm trực diện với quyết định của Quốc hội Mỹ về trợ cấp ACA, định mức Medicare Advantage và quy định PBM.", "Quốc hội chia rẽ thường trì hoãn cải tổ triệt để, hoặc chính sách tăng hỗ trợ bảo hiểm giúp biên lợi nhuận phục hồi."
        if is_pharma:
            return -2, "Chịu rủi ro đàm phán giá thuốc Medicare (IRA) và sức ép giảm chi phí y tế công từ Quốc hội Mỹ.", "Thuốc sinh học đột phá mới (GLP-1, ung thư đích) vẫn giữ được quyền định giá trong giai đoạn bảo hộ sáng chế."
        if slug in ("v", "ma", "axp", "goog", "meta", "amzn", "aapl", "bkng"):
            return -1, "Chịu giám sát chống độc quyền DOJ/FTC hoặc dự luật phí quẹt thẻ (Credit Card Competition Act).", "Thủ tục kiện tụng và kháng cáo kéo dài nhiều năm, hạn chế tác động ngắn hạn lên dòng tiền cốt lõi."
        if slug in ("xom", "cvx", "cop", "lmt", "rtx", "gd", "pltr", "crcl", "coin", "hood"):
            return 2, "Hưởng lợi nếu chính sách Mỹ ưu tiên cấp phép dầu khí, ngân sách quốc phòng và khung pháp lý crypto/stablecoin.", "Biến động kết quả bầu cử giữa kỳ hoặc áp lực thâm hụt ngân sách liên bang có thể làm chệch tiến độ thực thi."
        if is_eu and cat in ("Quốc phòng & An ninh",):
            return 2, "Áp lực chia sẻ gánh nặng NATO từ Mỹ buộc Châu Âu đẩy nhanh tự chủ và tăng chi ngân sách quốc phòng.", "Rủi ro đàm phán hòa bình sớm hoặc rào cản mua sắm nội khối EU làm chậm thanh toán hợp đồng."
        return 0, "Phơi nhiễm chính sách Quốc hội Mỹ ở mức vừa phải, phụ thuộc chủ yếu vào thuế TNDN chung.", "Thay đổi thuế suất doanh nghiệp (21% vs 28%) hoặc chính sách khấu hao CapEx vẫn tạo biến động EPS toàn thị trường."

    # 5. inflation_oil_shock
    if sc_id == "inflation_oil_shock":
        if cat == "Năng lượng & Dầu khí":
            return 3, "Hưởng lợi trực tiếp và mạnh nhất: giá dầu/khí leo thang khuếch đại FCF thượng nguồn và cổ tức/buyback.", "Rủi ro giá dầu quá nóng dẫn đến phá hủy cầu (suy thoái) hoặc thuế lợi nhuận bất thường tại Anh/EU."
        if is_gold or slug in ("fcx", "lumi", "bol", "nue", "ssabb", "cat", "de"):
            return 2, "Tài sản cứng và hàng hóa công nghiệp tăng giá giúp bù đắp chi phí năng lượng, giữ biên gộp tốt.", "Giá diesel/điện tăng mạnh vẫn đẩy chi phí khai thác (AISC) lên cao nếu giá kim loại chững lại."
        if slug in ("v", "ma", "axp"):
            return 2, "Mô hình thu % trên giá trị thanh toán danh nghĩa hưởng lợi tự nhiên khi mặt bằng giá hàng hóa/nhiên liệu tăng.", "Lạm phát kéo dài quá mức sẽ ăn mòn chi tiêu giải trí và du lịch xuyên biên giới của người tiêu dùng."
        if slug in ("cost", "wmt", "axfo", "ko", "pep", "apotea"):
            return 1, "Sức mạnh quy mô và danh mục hàng thiết yếu cho phép chuyển chi phí đầu vào và thu hút khách tiết kiệm.", "Khách hàng dịch chuyển sang hàng nhãn riêng biên thấp hơn hoặc cắt giảm nhóm hàng gia dụng tùy ý."
        if cat == "Hàng không":
            return -3, "Nhiên liệu hàng không là cấu phần chi phí lớn nhất; cú sốc giá dầu $100+ nhanh chóng thổi bay lợi nhuận.", "Các hãng phòng hộ nhiên liệu tốt (như RYAAY) hoặc sở hữu nhà máy lọc dầu chịu đòn nhẹ hơn và giành thị phần."
        if cat in ("Tiêu dùng & Bán lẻ", "Công nghiệp & Ô tô"):
            return -1, "Lạm phát bào mòn sức mua hộ gia đình và đẩy chi phí logistics, nguyên liệu đầu vào tăng cao.", "Doanh nghiệp sở hữu thương hiệu định vị cao hoặc hợp đồng chuyển chi phí (pass-through) bảo vệ tốt biên lợi nhuận."
        return 0, "Chi phí tiền lương/vận hành nhích tăng nhưng không bị sốc nhiên liệu trực diện.", "Tác động gián tiếp thông qua lãi suất Fed phải neo cao lâu hơn để kiềm chế lạm phát."

    # 6. geopolitics_nato
    if sc_id == "geopolitics_nato":
        if is_telecom:
            if slug == "ericb":
                return 1, "An ninh hạ tầng số NATO thúc đẩy thay thế hoàn toàn thiết bị Trung Quốc và đầu tư mạng 5G chuyên dụng quốc phòng tại Châu Âu/Mỹ.", "Áp lực chuỗi cung ứng linh kiện và ngân sách nhà mạng châu Âu phân tán có thể làm tiến độ nâng cấp RAN diễn ra từng bước."
            if slug == "gsat":
                return 1, "Kết nối vệ tinh trực tiếp thiết bị (D2D) và hạ tầng dự phòng khẩn cấp ngày càng được ưu tiên trong bối cảnh xung đột địa chính trị.", "Thị giá chủ yếu vẫn bám sát tiến độ đóng thương vụ mua lại của Amazon ($90/cp)."
            return 0, "Hoạt động viễn thông nội địa Bắc Mỹ và Bắc Âu ít chịu tác động trực tiếp từ xung đột biên giới.", "Rủi ro tấn công mạng nhắm vào hạ tầng viễn thông trọng yếu (Telia, Telenor, Verizon) đòi hỏi duy trì chi phí bảo mật cao."
        if is_cyber:
            if slug == "gen":
                return 1, "Lo ngại an toàn số cá nhân gia tăng nhẹ trong bất ổn địa chính trị, hỗ trợ giữ chân thuê bao bảo mật tiêu dùng.", "Không hưởng lợi trực tiếp từ ngân sách an ninh quốc gia/NATO như nhóm bảo mật hạ tầng doanh nghiệp."
            return 2, "Chiến tranh mạng cấp nhà nước (state-sponsored) và yêu cầu bảo vệ hạ tầng trọng yếu NATO (NIS2/DORA) thúc đẩy ngân sách an ninh mạng cấp tốc.", "Một phần dự án nâng cấp hạ tầng mạng quy mô lớn của chính phủ có chu kỳ đấu thầu kéo dài nhiều quý."
        if cat == "Quốc phòng & An ninh":
            return 3, "Hưởng lợi cấu trúc nhiều năm từ chu kỳ tái vũ trang NATO (2%-3,5% GDP), lấp đầy order backlog kỷ lục.", "Nút thắt chuỗi cung ứng thuốc nổ/động cơ hoặc thỏa thuận ngừng bắn đột ngột có thể kích hoạt nhịp chốt lời bội số cao."
        if slug in ("ba", "gd", "ge", "air", "pltr", "spcx"):
            return 2, "Đơn hàng quốc phòng, tên lửa, vệ tinh và phần mềm chiến trường AI tăng tốc cùng ngân sách an ninh.", "Mảng hàng không dân dụng (như BA, AIR, GE) có thể chậm lại gián tiếp nếu xung đột lan rộng làm giảm lưu lượng bay quốc tế."
        if cat == "Năng lượng & Dầu khí" or is_gold or slug in ("mp", "uamy"):
            return 2, "Căng thẳng địa chính trị nâng giá bảo chứng năng lượng ngoài Nga, vàng trú ẩn và khoáng sản chiến lược.", "Can thiệp chính trị xả kho dự trữ dầu chiến lược (SPR) hoặc hạ nhiệt xung đột nhanh sẽ thu hẹp phần bù địa chính trị."
        if cat == "Hàng không" or slug in ("bkng", "abnb", "rcl"):
            return -2, "Nguy cơ đóng cửa không phận, phụ phí bảo hiểm chiến tranh và tâm lý e ngại du lịch quốc tế.", "Nhu cầu du lịch nội địa tại Mỹ và Châu Âu thường dịch chuyển thay thế tuyến đường bay rủi ro cao."
        if cat == "Bán dẫn & Phần cứng":
            return -2, "Chuỗi cung ứng phụ thuộc lớn vào công suất đúc chip và đóng gói tại Đài Loan/Hàn Quốc.", "Khách hàng phương Tây đẩy mạnh dự trữ tồn kho an toàn và thúc đẩy nội địa hóa nhà máy sản xuất tại Mỹ/EU."
        return 0, "Tác động trực tiếp thấp trừ khi xung đột lan rộng thành suy thoái thương mại toàn cầu.", "Cần theo dõi rủi ro đứt gãy tuyến vận tải biển qua Biển Đỏ/eo biển Hormuz làm tăng chi phí bảo hiểm và cước tàu."

    # 7. ai_capex_slowdown
    if sc_id == "ai_capex_slowdown":
        if is_telecom:
            if slug in ("ericb", "gsat"):
                return 0, "Ít phụ thuộc vào chu kỳ đầu tư GPU trung tâm dữ liệu; Ericsson bám theo chu kỳ mạng di động RAN còn Globalstar neo theo thương vụ Amazon.", "Xu hướng ứng dụng AI vào tối ưu hóa mạng lưới vẫn hỗ trợ hiệu quả vận hành dài hạn."
            return 1, "Dòng tiền tổ chức thường xoay vòng sang nhóm viễn thông phòng thủ tạo FCF cao và cổ tức tiền mặt đều đặn khi cơn sốt CapEx AI hạ nhiệt.", "Tốc độ tăng trưởng doanh thu dịch vụ hữu cơ của nhà mạng chỉ ở mức 1,5%-6%/năm nên khó tạo đột biến bội số."
        if is_invest:
            if slug == "9984":
                return -3, "Phơi nhiễm trực diện nhất với chu kỳ AI qua cổ phần Arm Holdings, cam kết Stargate/OpenAI và danh mục công nghệ Vision Fund.", "Tài sản lõi ngoài AI và dòng tiền viễn thông Nhật (SoftBank Corp) giúp tạo lớp đệm thanh khoản."
            if slug == "prx":
                return -2, "Danh mục gắn chặt với cổ phần Tencent và hệ sinh thái thương mại/AI tiêu dùng toàn cầu, nhạy cảm với điều chỉnh định giá công nghệ.", "Chương trình mua lại cổ phiếu quỹ mở (open-ended buyback) tận dụng chiết khấu NAV lớn để tạo giá trị trên mỗi cổ phiếu."
            if slug == "bn":
                return -1, "Kế hoạch đầu tư trung tâm dữ liệu và điện năng cho AI (Brookfield Infrastructure/Renewable) có thể giãn tiến độ nếu Hyperscalers giảm tốc.", "Hợp đồng điện lực/hạ tầng dài hạn (take-or-pay/PPA) với Big Tech giúp bảo vệ dòng tiền thuê ổn định."
            if slug == "brkb":
                return 1, "Tỷ trọng tiền mặt và kinh tế thực cực lớn giúp Berkshire ít chịu tổn thương khi định giá AI hạ nhiệt, thậm chí có cơ hội giải ngân giá rẻ.", "Cổ phần lớn tại Apple vẫn tạo biến động sổ sách ngắn hạn theo nhóm công nghệ vốn hóa lớn."
            return 0, "Danh mục đầu tư tập trung vào công nghiệp tự động hóa, y tế và tài chính châu Âu (INVEb, INDUc), ít phụ thuộc trực tiếp vào chi tiêu GPU AI.", "Các công ty con như Atlas Copco (mảng bán dẫn/chân không) và ABB có mức độ gắn kết gián tiếp nhất định với CapEx công nghệ."
        if is_cyber:
            if slug == "net":
                return -1, "Kỳ vọng mở rộng công suất suy luận biên (Workers AI / Quantum Leap) khiến NET nhạy hơn phần còn lại của nhóm an ninh mạng nếu CapEx AI chững.", "Nhu cầu Zero Trust và ứng dụng CDN/WAF cốt lõi vẫn tạo dòng tiền tăng trưởng >25% độc lập với chi tiêu GPU trung tâm dữ liệu."
            return 0, "An ninh mạng là khoản chi bắt buộc vận hành (không phụ thuộc chu kỳ CapEx phần cứng AI), thậm chí hưởng lợi khi doanh nghiệp dùng AI tấn công và buộc phòng thủ tương ứng.", "Nếu chững CapEx AI kéo tâm lý nhóm công nghệ/SaaS điều chỉnh chung, bội số nhóm tăng trưởng cao vẫn chịu áp lực ngắn hạn."
        if slug in ("nvda", "tsm", "skhy", "mu", "avgo", "amd", "lrcx", "amat", "mrvl", "dell", "crwv", "nbis", "orcl"):
            return -3, "Rủi ro trực diện nhất nếu Hyperscalers tạm dừng tốc độ tăng CapEx AI để tiêu hóa công suất phần cứng.", "Rào cản cạnh tranh sống còn (Prisoner's Dilemma) khiến các Big Tech rất khó dừng đột ngột đầu tư hạ tầng AI thế hệ kế tiếp."
        if slug in ("msft", "meta", "goog", "amzn", "gev", "enr1n", "abb", "mtrs", "spcx", "ant", "pltr", "atcob"):
            return -2, "Đơn hàng hạ tầng điện/làm mát/cloud AI giảm tốc hoặc áp lực khấu hao tài sản GPU cao khiến định giá nén lại.", "Hyperscalers được giải tỏa gánh nặng đốt FCF còn nhóm lưới điện (GEV, ENR1n, ABB) vẫn còn backlog thiếu hụt điện cấu trúc nhiều năm."
        if cat in ("Y tế & Dược phẩm", "Tiêu dùng & Bán lẻ", "Năng lượng & Dầu khí") or slug in ("shba", "nem", "lug"):
            return 1, "Dòng tiền tổ chức có xu hướng xoay vòng sang nhóm phòng thủ tạo tiền mặt ổn định khi cơn sốt CapEx AI hạ nhiệt.", "Nếu AI hạ nhiệt kéo thị trường chứng khoán chung điều chỉnh mạnh, nhóm phòng thủ ít khi tăng mạnh về giá tuyệt đối mà chủ yếu vượt trội tương đối."
        return 0, "Ít phụ thuộc vào chu kỳ đầu tư máy chủ trung tâm dữ liệu AI.", "Làn sóng phần mềm và doanh nghiệp ứng dụng AI thậm chí hưởng lợi từ giá thành suy luận/token giảm sâu."

    # 8. credit_recession
    if sc_id == "credit_recession":
        if is_telecom:
            if slug == "ericb":
                return -1, "Các nhà mạng toàn cầu thường trì hoãn mở rộng CapEx thiết bị mạng 5G RAN trong suy thoái kinh tế, gây áp lực lên doanh số Networks.", "Vị thế tiền mặt ròng (+13,45B SEK) và nguồn thu bản quyền IPR ~13,5B SEK/năm bảo vệ khả năng sinh tồn vững vàng."
            if slug == "gsat":
                return 0, "Thương vụ sáp nhập bằng tiền mặt/cổ phiếu với Amazon ($11,57B) làm lớp đệm bảo vệ cổ phiếu khỏi suy thoái tín dụng thông thường.", "Rủi ro spread nới rộng tạm thời nếu thị trường chung bán tháo và đặt câu hỏi về điều kiện đóng giao dịch."
            return 1, "Kết nối di động và internet là tiện ích thiết yếu cuối cùng bị cắt giảm; dòng tiền FCF ổn định giúp VZ, TMUS, TEL, TEL2b, TELIA giữ vững cổ tức.", "Phân khúc doanh nghiệp (B2B) và cước chuyển vùng quốc tế (roaming) có thể suy giảm nhẹ trong suy thoái."
        if is_invest:
            if slug == "brkb":
                return 2, "Pháo đài tiền mặt T-bills khổng lồ và nguồn thu bảo hiểm phi chu kỳ cho phép Berkshire vừa đứng vững vừa mua thâu tóm tài sản giá hời trong suy thoái.", "Mảng đường sắt (BNSF), bán lẻ và bất động sản suy giảm nhẹ lợi nhuận hoạt động theo chu kỳ kinh tế."
            if slug in ("9984", "bn"):
                return -2, "Suy thoái tín dụng gây áp lực lên định giá danh mục đầu tư tư nhân, bất động sản thương mại (BN) và cấu trúc đòn bẩy của SoftBank (9984).", "Đệm thanh khoản lớn và đối tác tổ chức giúp tránh rủi ro bán tháo tài sản bắt buộc (forced selling)."
            return 0, "Chiết khấu NAV có thể nới rộng ngắn hạn trong hoảng loạn thị trường, nhưng đòn bẩy siêu thấp (INVEb/INDUc) và tiền mặt lớn (PRX) bảo vệ khả năng trụ vững.", "Cổ tức nhận về từ các công ty công nghiệp/ngân hàng trong danh mục (Volvo, Sandvik, SHB, ABB) có thể đi ngang trong năm suy thoái."
        if is_cyber:
            if slug in ("panw", "crwd", "ftnt", "chkp", "gen"):
                return 1, "Ngân sách bảo mật lõi nằm trong nhóm chi phí CNTT cuối cùng bị cắt giảm; các hãng nền tảng đầu ngành hút đơn hàng hợp nhất từ đối thủ nhỏ.", "Tốc độ mở rộng hợp đồng mới (upsell) vẫn chậm lại khi khách hàng đóng băng tuyển dụng hoặc siết chi phí gia tăng."
            return -1, "Doanh nghiệp siết chi phí IT làm kéo dài chu kỳ chốt đơn mới (Okta, Zscaler, SentinelOne) hoặc ảnh hưởng phân khúc doanh nghiệp vừa/gắn với lưu lượng.", "Tỷ lệ giữ chân gộp cao (>95%) và hợp đồng định kỳ nhiều năm giúp giảm thiểu sụt giảm doanh thu đột ngột."
        if is_pharma or is_insurer or cat == "Quốc phòng & An ninh" or is_gold:
            return 2, "Nhu cầu thiết yếu hoặc hợp đồng chính phủ giúp doanh thu và dòng tiền đứng vững xuyên suy thoái.", "Bội số định giá cổ phiếu phòng thủ có thể bị chốt lời nếu nhà đầu tư bắt đáy cổ phiếu chu kỳ ngay khi có gói kích thích."
        if slug in ("cost", "wmt", "axfo", "ko", "pep", "mcd", "apotea"):
            return 2, "Hàng thiết yếu và bán lẻ giá trị hưởng lợi xu hướng thắt chặt chi tiêu (trade-down) của người tiêu dùng.", "Người tiêu dùng có thể chuyển dịch sang mặt hàng cơ bản biên gộp mỏng hơn và đòi hỏi khuyến mãi nhiều hơn."
        if cat == "Hàng không" or is_fintech_credit or slug in ("c", "bac", "wfc", "dbk", "rcl", "anf", "lulu", "f", "gm", "ba", "crwv", "ssabb", "fcx"):
            return -2, "Nhu cầu chu kỳ giảm mạnh kết hợp nợ vay cao hoặc gia tăng trích lập dự phòng rủi ro tín dụng.", "Phản ứng hạ lãi và bơm thanh khoản của NHTW thường giúp các cổ phiếu chu kỳ có bảng cân đối khỏe tạo đáy sớm trước GDP."
        if is_bank:
            return -1, "Suy thoái kéo tăng nợ xấu (NPL) và chững tăng trưởng tín dụng, dù đệm vốn CET1 dày giúp chống đỡ.", "Các ngân hàng dẫn đầu (JPM, NDASE) thường hút tiền gửi an toàn và gom thị phần khi đối thủ nhỏ suy yếu."
        return -1, "Tăng trưởng doanh thu chậm lại do ngân sách doanh nghiệp và người tiêu dùng thắt chặt.", "Doanh nghiệp nắm tiền mặt ròng lớn và hợp đồng SaaS/bảo trì định kỳ sẽ giữ dòng tiền ổn định hơn ngành."

    # 9. usd_surge
    if sc_id == "usd_surge":
        if is_cyber:
            return -1, "Các hãng an ninh mạng Mỹ có tỷ trọng doanh thu EMEA/APAC đáng kể (40%-58%) chịu lực cản quy đổi tỷ giá khi USD tăng mạnh.", "Phần lớn hợp đồng định giá bằng USD hoặc báo cáo bổ sung theo tỷ giá cố định (constant currency), hạn chế tác động lên FCF dài hạn."
        if is_eu or reg == "Châu Á & Quốc tế":
            return 2, "Doanh thu hoặc định giá sản phẩm gắn chặt USD trong khi phần lớn chi phí/niêm yết bằng nội tệ ngoài Mỹ giúp biên quy đổi mở rộng.", "Hợp đồng phòng hộ tỷ giá (FX hedge) hoặc chi phí đầu vào USD (như nhiên liệu/máy bay của hàng không EU) có thể đảo ngược tác động."
        if is_us and cat in ("Công nghệ & AI", "Phần mềm & Nền tảng", "Bán dẫn & Phần cứng", "Tiêu dùng & Bán lẻ", "Y tế & Dược phẩm"):
            return -1, "Tỷ trọng doanh thu quốc tế đáng kể chịu lực cản quy đổi tỷ giá (FX headwind) khi báo cáo bằng USD.", "Chênh lệch tỷ giá thường được phản ánh theo doanh thu tính bằng ngoại tệ (constant currency) nên ít làm thay đổi định giá nội tại dài hạn."
        return 0, "Cơ cấu doanh thu và chi phí cân bằng tương đối theo đồng tiền báo cáo chính.", "Biến động tỷ giá quá nhanh vẫn có thể gây thắt chặt thanh khoản toàn cầu trong ngắn hạn."

    # 10. crypto_policy
    if sc_id == "crypto_policy":
        if slug in ("crcl", "coin", "hood", "etor"):
            return 3, "Tác động trực tiếp hàng đầu từ khung pháp lý Stablecoin/Crypto (GENIUS Act/MiCA) và thanh khoản thị trường tài sản số.", "Nén phí giao dịch cạnh tranh và rủi ro lãi suất Fed giảm đồng thời (với CRCL) có thể thu hẹp biên lợi nhuận ròng."
        if slug in ("sofi", "v", "ma", "klar", "nvda", "tsla", "amd", "grab"):
            return 1, "Hưởng lợi gián tiếp từ tích hợp thanh toán stablecoin xuyên biên giới hoặc nhu cầu hạ tầng phần cứng/hệ sinh thái.", "Đóng góp từ mảng crypto chỉ chiếm tỷ trọng nhỏ hoặc mang tính thử nghiệm trong tổng cơ cấu lợi nhuận."
        return 0, "Hoạt động kinh doanh cốt lõi không phụ thuộc trực tiếp vào chính sách tài sản số.", "Xu hướng thanh toán blockchain/tokenization mới chỉ tác động dài hạn tới hạ tầng tài chính."

    # 11. cuba_caribbean_crisis
    if sc_id == "cuba_caribbean_crisis":
        if slug in ("rcl", "aal"):
            return -3, "Tác động trực diện từ vụ không kích Havana 28/12/2026: đóng không phận Cuba/hủy chuyến Miami hoặc bất ổn hành trình du thuyền Caribe mùa đông.", "Tác động mang tính sự kiện ngắn hạn nếu xung đột sớm hạ nhiệt."
        if slug in ("dal", "ual"):
            return -2, "Đóng không phận Cuba và phần bù giá nhiên liệu bay gây áp lực trực tiếp lên cổ phiếu hàng không Mỹ.", "Mạng lưới bay đa dạng ngoài Caribe giúp giảm chấn đáng kể."
        if cat == "Hàng không" or slug in ("bkng", "abnb"):
            return -1, "Chịu tác động gián tiếp từ phần bù giá dầu nhích tăng và tâm lý thận trọng du lịch vùng Caribe mùa đông.", "Hành khách Châu Âu và nội địa Mỹ có thể chuyển điểm đến thay vì hủy toàn bộ kế hoạch."
        if slug == "lmt":
            return 3, "F-35 Lightning II trực tiếp thực hiện không kích 32 đạn dẫn đường tại Cảng Havana ngày 28/12/2026.", "Số đạn một đợt nhỏ về doanh thu; tác động chủ yếu là tâm lý sẵn sàng quốc phòng."
        if slug in ("rtx", "gd", "pltr", "spcx"):
            return 2, "Củng cố nhu cầu bổ sung đạn dược dẫn đường chính xác, hải quân và ISR/vệ tinh cho SOUTHCOM.", "Mức độ tác động phụ thuộc việc xung đột chỉ là 1 đợt răn đe hay kéo dài."
        if cat == "Quốc phòng & An ninh":
            return 1, "Tâm lý phòng thủ hỗ trợ nhẹ nhóm cổ phiếu quốc phòng toàn cầu sau biến cố 28/12/2026.", "Hoạt động quân sự do SOUTHCOM Mỹ dẫn dắt nên lợi ích trực tiếp với nhà thầu Châu Âu hạn chế hơn."
        if cat == "Năng lượng & Dầu khí":
            return 1, "Giá dầu nhích tăng nhờ phần bù rủi ro Caribe/Vịnh Mexico và chi phí bảo hiểm tàu qua eo biển Florida/Yucatán.", "Cuba là nước nhập dầu (~40.000 thùng/ngày sản lượng nội địa), nên cú sốc cung dầu thực tế rất nhỏ."
        if is_gold:
            return 1, "Vàng hưởng lực mua trú ẩn an toàn sau biến cố địa chính trị 28/12/2026.", "Thanh khoản nghỉ lễ mỏng có thể làm dao động mạnh nếu căng thẳng sớm dịu."
        if is_cyber:
            return 1, "Căng thẳng Mỹ-Cuba làm gia tăng cảnh giác đối với tấn công mạng bất đối xứng nhắm vào hạ tầng Mỹ.", "Chủ yếu mang tính tâm lý phòng thủ, ít thay đổi ngay đơn hàng doanh nghiệp."
        return 0, "Phơi nhiễm doanh thu trực tiếp với Cuba không đáng kể; chỉ chịu tác động tâm lý rủi ro nhẹ trong phiên nghỉ lễ mỏng.", "Cần theo dõi nếu xung đột lan rộng làm gián đoạn vận tải Vịnh Mexico hoặc đẩy giá dầu tăng mạnh."

    return 0, "Tác động cân bằng hoặc không trọng yếu.", "Cần theo dõi thêm sự thay đổi trong hướng dẫn biên lợi nhuận của ban điều hành."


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
                tup = ov[sc_id]
                s_val = tup[0]
                r_txt = tup[1]
                c_txt = tup[2] if len(tup) > 2 else default_caveat_for(st, sc_id, s_val)
            else:
                s_val, r_txt, c_txt = default_score_and_reason(st, sc_id, raw, res, om)
            scores[sc_id] = {
                "score": clamp_score(s_val),
                "reason": r_txt.replace("\u2014", "-").replace("\u2013", "-"),
                "caveat": c_txt.replace("\u2014", "-").replace("\u2013", "-"),
            }
        items.append({
            "slug": slug,
            "symbol": st["symbol"],
            "name": st["name"],
            "category": st["category"],
            "sub_sector": st.get("sub_sector") or st["category"],
            "region": infer_region(st),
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
        "indicators": INDICATORS,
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
    total_sectors = len(sector_options)
    total_cnt = len(items)
    sector_opt_html = f'<option value="all">Tất cả {total_sectors} Ngành ({total_cnt} mã)</option>' + "".join(
        f'<option value="{html.escape(c)}">{html.escape(c)}</option>' for c in sector_options
    )

    html_doc = f"""<!DOCTYPE html>
<html lang="vi" class="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Dashboard Tác động Vĩ mô &amp; Chính sách lên Danh mục Cổ phiếu (10 Kịch bản × {total_cnt} Mã)</title>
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

    .callout {{ border-left: 4px solid var(--primary); background: var(--primary-soft); border-radius: 9px; padding: 14px 16px; margin-bottom: 14px; }}
    .callout h3 {{ margin: 0 0 6px; font-size: 16.5px; }}
    .callout p {{ margin: 0 0 6px; font-size: 13.5px; }}

    #sc-deep-analysis {{ display: flex; flex-direction: column; gap: 12px; margin-bottom: 16px; }}
    .deep-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }}
    @media (max-width: 920px) {{ .deep-grid {{ grid-template-columns: 1fr; }} }}
    .deep-card {{ background: var(--bg-subtle); border: 1px solid var(--border-strong); border-radius: 10px; padding: 13px 15px; }}
    .deep-card h4 {{ margin: 0 0 8px; font-size: 13.5px; color: var(--primary); text-transform: uppercase; letter-spacing: 0.02em; }}
    .deep-card ul {{ margin: 0; padding-left: 18px; display: flex; flex-direction: column; gap: 6px; font-size: 12.8px; }}
    .region-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 10px; }}
    .reg-card {{ background: var(--bg-card); border: 1px solid var(--border-strong); border-top: 3px solid var(--primary); border-radius: 9px; padding: 11px 13px; }}
    .reg-card strong {{ display: block; font-size: 13px; margin-bottom: 4px; }}
    .reg-verdict {{ display: inline-block; font-size: 11.2px; font-weight: 700; color: var(--warning); background: var(--warning-soft); padding: 2px 7px; border-radius: 5px; margin-bottom: 6px; }}
    .reg-card p {{ margin: 0; font-size: 12.4px; color: var(--muted); line-height: 1.48; }}
    .counter-box {{ background: var(--warning-soft); border: 1px solid var(--border-strong); border-left: 4px solid var(--warning); border-radius: 10px; padding: 13px 15px; }}
    .counter-box h4 {{ margin: 0 0 7px; font-size: 13.5px; color: var(--warning); }}
    .counter-box ul {{ margin: 0; padding-left: 18px; display: flex; flex-direction: column; gap: 5px; font-size: 12.8px; }}
    .watch-tags {{ display: flex; flex-wrap: wrap; gap: 6px; }}
    .watch-tag {{ font-size: 11.8px; padding: 5px 9px; border-radius: 7px; background: var(--bg-card); border: 1px solid var(--border-strong); color: var(--fg); }}
    .reg-badge {{ display: inline-block; padding: 1px 6px; border-radius: 4px; font-size: 10.5px; font-weight: 700; background: var(--bg-subtle); border: 1px solid var(--border-strong); color: var(--muted); margin-left: 4px; vertical-align: middle; }}
    .caveat-line {{ margin-top: 4px; padding-top: 4px; border-top: 1px dashed var(--border-strong); font-size: 11.8px; color: var(--muted); }}
    .caveat-line strong {{ color: var(--warning); }}
    details.neutral-box {{ margin-top: 16px; border: 1px solid var(--border-strong); border-radius: 10px; background: var(--bg-subtle); padding: 10px 14px; }}
    details.neutral-box summary {{ cursor: pointer; font-weight: 700; font-size: 13.5px; color: var(--fg); }}

    .ind-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; margin-bottom: 16px; }}
    @media (max-width: 920px) {{ .ind-grid {{ grid-template-columns: 1fr; }} }}
    .ind-card {{ background: var(--bg-subtle); border: 1px solid var(--border-strong); border-radius: 11px; padding: 13px 15px; display: flex; flex-direction: column; gap: 7px; }}
    .ind-head {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; flex-wrap: wrap; }}
    .ind-role {{ font-size: 10.8px; font-weight: 700; color: var(--primary); background: var(--primary-soft); padding: 2px 7px; border-radius: 5px; display: inline-block; margin-top: 2px; }}
    .ind-val-wrap {{ text-align: right; }}
    .ind-val {{ font-size: 18px; font-weight: 800; color: var(--fg); display: block; line-height: 1.1; }}
    .ind-zone-pill {{ font-size: 11px; font-weight: 700; padding: 2px 7px; border-radius: 999px; display: inline-block; margin-top: 3px; }}
    .gauge-wrap {{ position: relative; padding: 6px 0 4px; }}
    .gauge-bar {{ display: flex; height: 11px; border-radius: 999px; overflow: hidden; border: 1px solid var(--border-strong); }}
    .gauge-seg {{ height: 100%; }}
    .gauge-seg.pos {{ background: rgba(16, 185, 129, 0.72); }}
    .gauge-seg.neutral {{ background: rgba(56, 189, 248, 0.68); }}
    .gauge-seg.warn {{ background: rgba(245, 158, 11, 0.74); }}
    .gauge-seg.neg {{ background: rgba(239, 68, 68, 0.76); }}
    .gauge-needle {{ position: absolute; top: 2px; width: 4px; height: 19px; border-radius: 3px; background: var(--fg); border: 1px solid var(--bg-page); transform: translateX(-50%); pointer-events: none; box-shadow: 0 0 6px rgba(0,0,0,0.45); }}
    .gauge-legend {{ display: flex; flex-wrap: wrap; gap: 5px; font-size: 10.6px; color: var(--muted); }}
    .gauge-legend span {{ background: var(--bg-card); border: 1px solid var(--border); padding: 1px 6px; border-radius: 4px; }}
    .ind-slider {{ width: 100%; accent-color: var(--primary); cursor: pointer; margin: 2px 0; }}
    .ind-notes {{ font-size: 12px; color: var(--muted); display: flex; flex-direction: column; gap: 3px; border-top: 1px dashed var(--border-strong); padding-top: 6px; }}
    .ind-notes strong {{ color: var(--fg); }}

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
        <span class="badge">RAY DALIO ALL-WEATHER · {total_cnt} MÃ</span>
        <span class="brand-title">Dashboard Tác động Vĩ mô &amp; Chính sách lên Danh mục Đầu tư</span>
      </div>
      <div class="actions">
        <a class="btn" href="../index.html">&lt;- Thư viện Cổ phiếu</a>
        <a class="btn" href="../rotation/index.html">Sector Rotation (RRG)</a>
        <a class="btn" href="../rates/index.html">Lãi suất &amp; M2</a>
        <button class="btn" id="btn-theme" type="button">Đổi Sáng / Tối</button>
      </div>
    </div>
  </header>

  <main class="wrap">
    <section class="card hero">
      <h1>Mô phỏng Ảnh hưởng Vĩ mô, Thuế quan, Bầu cử &amp; Chính sách (Có lợi vs. Có hại)</h1>
      <p>
        Đánh giá trực diện mức độ hưởng lợi (<strong>+1 đến +3</strong>) hay chịu tổn thương (<strong>-1 đến -3</strong>) của toàn bộ <strong>{total_cnt} cổ phiếu</strong> (và riêng <strong>Danh mục bạn đang nắm giữ</strong>) trước các cú sốc lãi suất Fed, chiến tranh thương mại, thuế quan IEEPA/232, bầu cử Quốc hội Mỹ, lạm phát giá dầu, tái vũ trang NATO, chững CapEx AI, suy thoái tín dụng, tỷ giá USD và chính sách Crypto.
      </p>
    </section>

    <section class="card" id="portfolio-section">
      <div class="port-bar">
        <div>
          <strong style="font-size:16px;">1. Danh mục Cổ phiếu Tôi Đang Nắm Giữ (<span id="picked-count">0</span> mã được chọn)</strong>
          <div style="font-size:12.5px;color:var(--muted);">Chọn các mã bạn nắm giữ (tự động lưu trên trình duyệt) để stress-test riêng danh mục của bạn và tìm mã phòng vệ bổ sung.</div>
        </div>
        <div class="actions">
          <button class="btn btn-primary" id="btn-scope-toggle" type="button">Đang xem: Toàn bộ {total_cnt} mã</button>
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
        <button class="tab-btn" data-tab="tab-indicators" type="button">Chỉ số GDP · PCE · PPI · PMI -&gt; Lãi suất</button>
        <button class="tab-btn" data-tab="tab-multi" type="button">Kết hợp Nhiều Cú sốc Đồng thời (Multi-Shock)</button>
        <button class="tab-btn" data-tab="tab-heatmap" type="button">Ma trận Nhiệt 10 Kịch bản × Toàn Thư viện</button>
      </div>

      <div style="display:flex;flex-wrap:wrap;gap:10px;margin-bottom:14px;align-items:center;">
        <input id="filter-text" class="search-inp" type="search" placeholder="Tìm cổ phiếu trong bảng..." style="min-width:220px;flex:1;" />
        <select id="filter-sector" class="sel-inp">{sector_opt_html}</select>
        <select id="filter-region" class="sel-inp">
          <option value="all">Tất cả Khu vực ({total_cnt} mã)</option>
          <option value="Mỹ (US)">Mỹ (US)</option>
          <option value="Châu Âu &amp; Bắc Âu">Châu Âu &amp; Bắc Âu</option>
          <option value="Châu Á &amp; Quốc tế">Châu Á &amp; Quốc tế</option>
        </select>
      </div>

      <div class="tab-pane active" id="tab-single">
        <div class="sc-grid" id="sc-buttons">{sc_buttons_html}</div>
        <div class="callout" id="sc-summary-box"></div>
        <div id="sc-deep-analysis"></div>
        <div class="svg-box">
          <div class="svg-head">
            <strong style="font-size:14px;" id="sec-chart-title">Mức độ Tác động Trung bình theo {total_sectors} Nhóm Ngành (-3 -&gt; +3)</strong>
            <button class="btn" onclick="exportSVG('svg-sector-impact','macro-sector-impact.svg')" type="button">Tải SVG</button>
          </div>
          <div id="wrap-sector-impact"></div>
        </div>
        <div class="dual-tables">
          <div>
            <h3 style="margin:0 0 8px;color:var(--success);">Nhóm Hưởng lợi (+3 đến +1) · <span id="cnt-win">0</span> mã</h3>
            <div class="table-wrap">
              <table>
                <thead><tr><th>Mã &amp; Khu vực</th><th>Tác động</th><th>8HT / EV</th><th>Cơ chế Truyền dẫn &amp; Mặt trái</th></tr></thead>
                <tbody id="tbl-winners"></tbody>
              </table>
            </div>
          </div>
          <div>
            <h3 style="margin:0 0 8px;color:var(--error);">Nhóm Chịu bất lợi (-3 đến -1) · <span id="cnt-lose">0</span> mã</h3>
            <div class="table-wrap">
              <table>
                <thead><tr><th>Mã &amp; Khu vực</th><th>Tác động</th><th>8HT / EV</th><th>Cơ chế Rủi ro &amp; Điểm giảm nhẹ</th></tr></thead>
                <tbody id="tbl-losers"></tbody>
              </table>
            </div>
          </div>
        </div>
        <details class="neutral-box" id="neutral-section">
          <summary>Nhóm Tác động 2 Chiều / Trung tính (0 điểm) · <span id="cnt-neutral">0</span> mã (Bấm để xem phân tích 2 mặt)</summary>
          <div class="table-wrap" style="margin-top:10px;background:var(--bg-card);">
            <table>
              <thead><tr><th>Mã &amp; Khu vực</th><th>Tác động</th><th>8HT / EV</th><th>Lực kéo 2 Chiều &amp; Điều kiện Đảo chiều</th></tr></thead>
              <tbody id="tbl-neutral"></tbody>
            </table>
          </div>
        </details>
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

      <div class="tab-pane" id="tab-indicators">
        <div class="callout" style="margin-bottom:14px;">
          <h3>Phòng Thí nghiệm Chỉ số Vĩ mô &amp; Thanh chiếu Tác động Lãi suất (Leading vs. Coincident vs. Lagging)</h3>
          <p>
            Kéo từng thanh chỉ số (<strong>Core PCE, CPI, PPI, ISM PMI, Real GDP, Thất nghiệp U-3, Đường cong 10Y-2Y, High Yield Spread</strong>) hoặc chọn nhanh 5 chế độ vĩ mô bên dưới để xem thanh chiếu vượt ngưỡng nào sẽ ép <strong>Fed (Mỹ)</strong> và <strong>ECB / Riksbank (Châu Âu &amp; Bắc Âu)</strong> giữ/tăng/cắt lãi suất, đồng thời lọc ra ngay Top cổ phiếu hưởng lợi và tổn thương nhất.
          </p>
        </div>

        <div class="preset-row">
          <button class="btn btn-primary" onclick="applyIndPreset('goldilocks')" type="button">Hạ cánh Mềm (Goldilocks)</button>
          <button class="btn" onclick="applyIndPreset('overheat')" type="button">Kinh tế Quá nóng / Neo Lãi Cao</button>
          <button class="btn" onclick="applyIndPreset('stagflation')" type="button">Đình lạm (Stagflation)</button>
          <button class="btn" onclick="applyIndPreset('recession')" type="button">Suy thoái Tín dụng (Cắt Khẩn cấp)</button>
          <button class="btn" onclick="applyIndPreset('divergence')" type="button">Phân kỳ Mỹ Khỏe - EU/Bắc Âu Chậm</button>
          <button class="btn" onclick="pushIndicatorsToMulti()" type="button" style="margin-left:auto;border-color:var(--primary);color:var(--primary);">Đẩy tổ hợp sang Tab Multi-Shock -&gt;</button>
        </div>

        <div class="callout" id="ind-policy-summary"></div>

        <div class="svg-box">
          <div class="svg-head">
            <strong style="font-size:14px;">Thanh chiếu Áp lực Lãi suất &amp; Động lực Chính sách Tổng hợp (Dovish &lt;- 0 -&gt; Hawkish)</strong>
            <button class="btn" onclick="exportSVG('svg-rate-meter','macro-rate-meter.svg')" type="button">Tải SVG</button>
          </div>
          <div id="wrap-rate-meter"></div>
        </div>

        <div class="ind-grid" id="ind-sliders-grid"></div>

        <div class="dual-tables" id="ind-stock-impact">
          <div>
            <h3 style="margin:0 0 8px;color:var(--success);">Top Cổ phiếu Hưởng lợi với Bộ Chỉ số Đang chọn</h3>
            <div class="table-wrap">
              <table>
                <thead><tr><th>Mã &amp; Khu vực</th><th>Điểm Tổng hợp</th><th>8HT / EV</th><th>Động lực Truyền dẫn Chính</th></tr></thead>
                <tbody id="tbl-ind-win"></tbody>
              </table>
            </div>
          </div>
          <div>
            <h3 style="margin:0 0 8px;color:var(--error);">Top Cổ phiếu Chịu Áp lực với Bộ Chỉ số Đang chọn</h3>
            <div class="table-wrap">
              <table>
                <thead><tr><th>Mã &amp; Khu vực</th><th>Điểm Tổng hợp</th><th>8HT / EV</th><th>Rủi ro Chính &amp; Điểm Giảm nhẹ</th></tr></thead>
                <tbody id="tbl-ind-lose"></tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </section>
  </main>

  <script id="macro-matrix-data" type="application/json">{payload_json}</script>
  <script>
    (function () {{
      var M = JSON.parse(document.getElementById("macro-matrix-data").textContent);
      var rawHash = (window.location.hash || "").replace("#", "");
      var activeSc = rawHash;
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

      function shortReg(r) {{
        if (!r) return "";
        if (r.indexOf("Châu Âu") !== -1) return "EU/Bắc Âu";
        if (r.indexOf("Châu Á") !== -1) return "Châu Á/QT";
        return "Mỹ";
      }}

      function getFilteredStocks() {{
        var q = (document.getElementById("filter-text").value || "").trim().toLowerCase();
        var sec = document.getElementById("filter-sector").value;
        var reg = document.getElementById("filter-region").value;
        return M.stocks.filter(function (s) {{
          if (onlyPortfolio && picked.length && picked.indexOf(s.slug) === -1) return false;
          if (sec !== "all" && s.category !== sec) return false;
          if (reg !== "all" && s.region !== reg) return false;
          if (q && (s.symbol + " " + s.name + " " + s.sub_sector + " " + s.category + " " + (s.region || "")).toLowerCase().indexOf(q) === -1) return false;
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
          scopeBtn.textContent = "Đang xem: Toàn bộ " + M.stocks.length + " mã";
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

        var an = scObj.analysis || {{}};
        var regCards = (an.regional_split || []).map(function (rg) {{
          return '<div class="reg-card"><strong>' + esc(rg.region) + '</strong>' +
            '<span class="reg-verdict">' + esc(rg.verdict) + '</span>' +
            '<p>' + esc(rg.detail) + '</p></div>';
        }}).join("");
        var transList = (an.transmission || []).map(function (t) {{ return '<li>' + esc(t) + '</li>'; }}).join("");
        var counterList = (an.counter_thesis || []).map(function (c) {{ return '<li>' + esc(c) + '</li>'; }}).join("");
        var watchHtml = (an.watch_indicators || []).map(function (w) {{ return '<span class="watch-tag">' + esc(w) + '</span>'; }}).join("");
        document.getElementById("sc-deep-analysis").innerHTML =
          '<div class="deep-card"><h4>Phân hóa Khu vực &amp; Cấu trúc Doanh nghiệp (US vs. EU/Bắc Âu vs. Toàn cầu)</h4><div class="region-grid">' + regCards + '</div></div>' +
          '<div class="deep-grid">' +
            '<div class="deep-card"><h4>Chuỗi Truyền dẫn Kinh tế 3 Bước</h4><ul>' + transList + '</ul></div>' +
            '<div class="counter-box"><h4>Mặt trái &amp; Bẫy Tư duy Phiến diện (Phản đề Charlie Munger)</h4><ul>' + counterList + '</ul></div>' +
          '</div>' +
          '<div class="deep-card"><h4>Chỉ báo Thực địa Cần Theo dõi</h4><div class="watch-tags">' + watchHtml + '</div></div>';

        var rows = getFilteredStocks();
        // Compute sector averages across filtered region/portfolio (or all 135)
        var regSel = document.getElementById("filter-region").value;
        var baseSet = M.stocks.filter(function (s) {{
          if (onlyPortfolio && picked.length && picked.indexOf(s.slug) === -1) return false;
          if (regSel !== "all" && s.region !== regSel) return false;
          return true;
        }});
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
        var neuts = rows.filter(function (s) {{ return s.scores[scObj.id].score === 0; }}).sort(function (a, b) {{
          return (b.score_avg || 0) - (a.score_avg || 0);
        }});
        document.getElementById("cnt-win").textContent = wins.length;
        document.getElementById("cnt-lose").textContent = loses.length;
        document.getElementById("cnt-neutral").textContent = neuts.length;

        function buildRows(list) {{
          if (!list.length) return '<tr><td colspan="4" style="color:var(--muted);">Không có mã nào trong bộ lọc hiện tại.</td></tr>';
          return list.map(function (s) {{
            var entry = s.scores[scObj.id];
            var evS = s.ev_upside != null ? ((s.ev_upside >= 0 ? "+" : "") + fmtN(s.ev_upside, 1) + "%") : "N/A";
            var cav = entry.caveat ? '<div class="caveat-line"><strong>Mặt trái / Lưu ý:</strong> ' + esc(entry.caveat) + '</div>' : '';
            return '<tr>' +
              '<td><a href="../' + esc(s.slug) + '/index.html"><strong>' + esc(s.symbol) + '</strong></a><span class="reg-badge">' + esc(shortReg(s.region)) + '</span><br/><span style="font-size:11px;color:var(--muted);">' + esc(s.name + ' · ' + s.category) + '</span></td>' +
              '<td>' + impPill(entry.score) + '</td>' +
              '<td><strong>' + (s.score_avg != null ? fmtN(s.score_avg, 1) : "N/A") + '/10</strong><br/><span style="font-size:11px;color:var(--muted);">EV: ' + evS + '</span></td>' +
              '<td>' + esc(entry.reason) + cav + '</td></tr>';
          }}).join("");
        }}
        document.getElementById("tbl-winners").innerHTML = buildRows(wins);
        document.getElementById("tbl-losers").innerHTML = buildRows(loses);
        document.getElementById("tbl-neutral").innerHTML = buildRows(neuts);

        var hasActiveFilter = (document.getElementById("filter-sector").value !== "all") ||
          (regSel !== "all") || Boolean((document.getElementById("filter-text").value || "").trim()) ||
          (onlyPortfolio && picked.length > 0);
        document.getElementById("neutral-section").open = hasActiveFilter && neuts.length > 0;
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
            if (!topPos || v > topPos.v) topPos = {{ id: id, v: v, s: s.scores[id].score, r: s.scores[id].reason, c: s.scores[id].caveat }};
            if (!topNeg || v < topNeg.v) topNeg = {{ id: id, v: v, s: s.scores[id].score, r: s.scores[id].reason, c: s.scores[id].caveat }};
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
          return '<tr><td><a href="../' + esc(s.slug) + '/index.html"><strong>' + esc(s.symbol) + '</strong></a><span class="reg-badge">' + esc(shortReg(s.region)) + '</span><br/><span style="font-size:11px;color:var(--muted);">' + esc(s.name) + '</span></td>' +
            '<td>' + esc(s.category) + '</td><td>' + (s.score_avg != null ? fmtN(s.score_avg, 1) : "N/A") + '/10 · EV ' + evS + '</td>' +
            '<td><span class="imp-pill ' + cCls + '">' + (r.combined >= 0 ? "+" : "") + fmtN(r.combined, 2) + '</span></td>' +
            '<td>' + (r.driver ? (esc(r.driver.r) + (r.driver.c ? '<div class="caveat-line"><strong>Lưu ý:</strong> ' + esc(r.driver.c) + '</div>' : '')) : "-") + '</td></tr>';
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
            return '<td class="heat-cell interactive-node" data-tip="' + esc(s.symbol + ' (' + shortReg(s.region) + ') · ' + sc.short + ': ' + ent.reason + (ent.caveat ? ' | Lưu ý: ' + ent.caveat : '')) + '" style="background:' + bg + ';color:' + fg + ';">' + (v > 0 ? "+" + v : v) + '</td>';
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

      // Tab 4: Macro Indicators & Rate-Transmission Lab
      var indValues = {{}};
      (M.indicators || []).forEach(function (ind) {{ indValues[ind.id] = ind.default; }});
      function clamp(v, lo, hi) {{ return Math.max(lo, Math.min(hi, v)); }}

      function findIndZone(ind, val) {{
        var zs = ind.zones || [];
        for (var i = 0; i < zs.length; i++) {{
          if (val <= zs[i].to || i === zs.length - 1) return zs[i];
        }}
        return zs[0] || {{ tone: "neutral", label: "", effect: "" }};
      }}

      function toneColors(tone) {{
        if (tone === "pos") return {{ bg: "rgba(16,185,129,0.18)", fg: "var(--success)" }};
        if (tone === "neg") return {{ bg: "rgba(239,68,68,0.20)", fg: "var(--error)" }};
        if (tone === "warn") return {{ bg: "rgba(245,158,11,0.18)", fg: "var(--warning)" }};
        return {{ bg: "rgba(56,189,248,0.16)", fg: "var(--primary)" }};
      }}

      function computeIndicatorState() {{
        var v = indValues;
        var infScore = clamp((v.core_pce - 2.0) * 45 + (v.cpi - 2.2) * 20 + (v.ppi - 2.0) * 16, -100, 100);
        var groScore = clamp((v.pmi - 50.0) * 6.5 + (v.gdp - 2.0) * 18 + (4.2 - v.unemp) * 32, -100, 100);
        var crdPart = v.yc_10_2 < 0 ? (v.yc_10_2 * 45) : (groScore < -20 ? -20 : Math.min(25, v.yc_10_2 * 20));
        var crdScore = clamp(((380 - v.hy_spread) / 4.2) + crdPart, -100, 100);
        var rateBias = clamp(0.58 * infScore + 0.32 * groScore + 0.28 * crdScore, -100, 100);

        var regimeTitle = "", fedStance = "", euStance = "";
        if (infScore >= 35 && groScore <= -20) {{
          regimeTitle = "Bế tắc Đình lạm (Stagflation Dilemma): Lạm phát neo cao ép Fed giữ lãi cao dù tăng trưởng chậm";
          fedStance = "Fed bị trói tay (Neo lãi cao / Chần chừ cắt) vì Core PCE/PPI vượt mục tiêu dù PMI/GDP yếu.";
          euStance = "ECB & Riksbank gặp khó hơn Mỹ: chi phí năng lượng/thuế quan giữ lạm phát trong khi công nghiệp EU/CRE Bắc Âu yếu.";
        }} else if (rateBias > 30) {{
          regimeTitle = "Áp lực Diều hâu (Hawkish / Higher for Longer): Lạm phát & Tăng trưởng nóng giữ lãi cao";
          fedStance = "Fed nghiêng về GIỮ LÃI CAO kéo dài hoặc cân nhắc TĂNG thêm nếu Core PCE > 2,6%-3,0%.";
          euStance = "Fed neo lãi cao giữ USD mạnh, hạn chế dư địa ECB/Riksbank cắt lãi nhanh và tăng áp lực lên vay thả nổi Bắc Âu.";
        }} else if (rateBias < -15 && groScore < -25) {{
          regimeTitle = "Tín hiệu Suy thoái / Thắt chặt Tín dụng: Fed buộc Cắt Lãi Khẩn cấp (Recession Cut)";
          fedStance = "Mất việc làm (U-3 tăng) + PMI < 46 + HY Spread giãn rộng kích hoạt chu kỳ cắt lãi nhanh cứu thanh khoản.";
          euStance = "ECB & Riksbank cắt lãi đồng pha nhưng hiệu quả nén NIM ngân hàng Bắc Âu rất nhanh; nhóm phòng thủ & vàng thắng lớn.";
        }} else if (rateBias < -15) {{
          regimeTitle = "Hạ cánh Mềm / Giảm phát Lành mạnh: Fed có dư địa Cắt Lãi Chủ động (Maintenance Cut)";
          fedStance = "Core PCE tiến sát 2,0% trong khi việc làm & tín dụng ổn cho phép Fed hạ dần lãi suất về mức trung tính.";
          euStance = "NHTW Châu Âu & Bắc Âu dễ dàng nới lỏng đồng bộ, giải tỏa gánh nặng BĐS thương mại Thụy Điển và thúc đẩy M&A.";
        }} else {{
          regimeTitle = "Vùng Cân bằng Phụ thuộc Dữ liệu (Hold / Data-Dependent Goldilocks)";
          fedStance = "Chưa đủ áp lực tăng thêm hay cắt gấp; thị trường xoay quanh từng số liệu Core PCE, PMI và Bảng lương hàng tháng.";
          euStance = "Châu Âu theo dõi sát chênh lệch lãi suất với Mỹ (Fed vs. ECB) và phục hồi đơn hàng công nghiệp.";
        }}

        var implied = {{}};
        var hW = clamp(Math.round(rateBias > 15 ? rateBias : 0), 0, 100);
        var cW = clamp(Math.round(rateBias < -10 ? Math.abs(rateBias) : (infScore < 10 && groScore > -10 ? 35 : 0)), 0, 100);
        var iW = clamp(Math.round(infScore > 15 ? infScore * 0.9 : 0), 0, 100);
        var rW = clamp(Math.round(groScore < -15 || crdScore < -20 ? Math.max(-groScore, -crdScore) : 0), 0, 100);
        var uW = clamp(Math.round(rateBias > 25 ? rateBias * 0.75 : 0), 0, 100);
        if (hW) implied.fed_hike = hW;
        if (cW) implied.fed_cut = cW;
        if (iW) implied.inflation_oil_shock = iW;
        if (rW) implied.credit_recession = rW;
        if (uW) implied.usd_surge = uW;
        if (!Object.keys(implied).length) implied.fed_cut = 40;

        return {{
          infScore: infScore, groScore: groScore, crdScore: crdScore, rateBias: rateBias,
          regimeTitle: regimeTitle, fedStance: fedStance, euStance: euStance, implied: implied
        }};
      }}

      function initIndicatorControls() {{
        var box = document.getElementById("ind-sliders-grid");
        if (!box) return;
        box.innerHTML = (M.indicators || []).map(function (ind) {{
          var span = ind.max - ind.min;
          var segs = (ind.zones || []).map(function (z) {{
            var pct = ((z.to - z.from) / span) * 100;
            return '<div class="gauge-seg ' + esc(z.tone) + '" style="width:' + pct.toFixed(2) + '%;" title="' + esc(z.label + ': ' + z.effect) + '"></div>';
          }}).join("");
          var legends = (ind.zones || []).map(function (z) {{
            return '<span>' + esc(z.label) + '</span>';
          }}).join("");
          return '<div class="ind-card" data-ind-card="' + esc(ind.id) + '">' +
            '<div class="ind-head">' +
              '<div><strong>' + esc(ind.name) + '</strong><br/><span class="ind-role">' + esc(ind.role) + '</span></div>' +
              '<div class="ind-val-wrap"><span class="ind-val" id="ind-val-' + esc(ind.id) + '"></span><span class="ind-zone-pill" id="ind-pill-' + esc(ind.id) + '"></span></div>' +
            '</div>' +
            '<div class="gauge-wrap">' +
              '<div class="gauge-bar">' + segs + '</div>' +
              '<div class="gauge-needle" id="ind-needle-' + esc(ind.id) + '"></div>' +
            '</div>' +
            '<input type="range" class="ind-slider" id="ind-rng-' + esc(ind.id) + '" min="' + ind.min + '" max="' + ind.max + '" step="' + ind.step + '" value="' + ind.default + '" />' +
            '<div class="gauge-legend">' + legends + '</div>' +
            '<div class="ind-notes">' +
              '<div><strong>Chuẩn NHTW:</strong> ' + esc(ind.cb_target) + '</div>' +
              '<div><strong>Truyền dẫn Lãi suất:</strong> ' + esc(ind.rate_transmission) + '</div>' +
              '<div><strong>Mặt trái / Bẫy đọc số:</strong> ' + esc(ind.pitfall) + '</div>' +
            '</div>' +
          '</div>';
        }}).join("");

        (M.indicators || []).forEach(function (ind) {{
          var rng = document.getElementById("ind-rng-" + ind.id);
          if (!rng) return;
          rng.addEventListener("input", function () {{
            indValues[ind.id] = Number(rng.value);
            updateIndicatorViews();
          }});
        }});
      }}

      function updateIndicatorViews() {{
        if (!M.indicators || !M.indicators.length) return;
        M.indicators.forEach(function (ind) {{
          var v = indValues[ind.id];
          var pct = clamp(((v - ind.min) / (ind.max - ind.min)) * 100, 1, 99);
          var z = findIndZone(ind, v);
          var tc = toneColors(z.tone);
          var valEl = document.getElementById("ind-val-" + ind.id);
          var pillEl = document.getElementById("ind-pill-" + ind.id);
          var needleEl = document.getElementById("ind-needle-" + ind.id);
          var rngEl = document.getElementById("ind-rng-" + ind.id);
          if (valEl) {{
            var dec = ind.step < 0.1 ? 2 : (ind.step < 1 ? 1 : 0);
            valEl.textContent = (v > 0 && ind.id === "yc_10_2" ? "+" : "") + fmtN(v, dec) + ind.unit;
          }}
          if (pillEl) {{
            pillEl.textContent = z.label + " -> " + z.effect;
            pillEl.style.background = tc.bg;
            pillEl.style.color = tc.fg;
          }}
          if (needleEl) needleEl.style.left = pct.toFixed(1) + "%";
          if (rngEl && Number(rngEl.value) !== v) rngEl.value = v;
        }});

        var st = computeIndicatorState();
        var sumBox = document.getElementById("ind-policy-summary");
        if (sumBox) {{
          sumBox.innerHTML =
            '<h3>' + esc(st.regimeTitle) + '</h3>' +
            '<p><strong>Phản ứng Fed (Mỹ):</strong> ' + esc(st.fedStance) + '</p>' +
            '<p style="margin:0;"><strong>Phản ứng ECB / Riksbank (EU &amp; Bắc Âu):</strong> ' + esc(st.euStance) + '</p>';
        }}

        // Render SVG Rate Meter
        var T = theme(), W = 1040, H = 200, cx = 670, maxB = 185;
        var bars = [
          {{ label: "1. Áp lực Lạm phát (Core PCE, CPI, PPI)", val: st.infScore, txt: st.infScore >= 15 ? "Đẩy lãi Cao" : (st.infScore <= -15 ? "Mở đường Cắt" : "Trung tính") }},
          {{ label: "2. Sức nóng Tăng trưởng & Việc làm (PMI, GDP, U-3)", val: st.groScore, txt: st.groScore >= 15 ? "Kinh tế Nóng" : (st.groScore <= -15 ? "Chậm / Suy yếu" : "Cân bằng") }},
          {{ label: "3. Điều kiện Tín dụng & Đường cong (HY, 10Y-2Y)", val: st.crdScore, txt: st.crdScore < -15 ? "Căng thẳng Tín dụng" : (st.crdScore > 15 ? "Lỏng / Dốc chuẩn" : "Ổn định") }},
          {{ label: "=> ĐỊNH HƯỚNG LÃI SUẤT FED TỔNG HỢP", val: st.rateBias, txt: st.rateBias > 25 ? "HAWKISH (Neo/Tăng)" : (st.rateBias < -15 ? "DOVISH (Cắt lãi)" : "HOLD / Trung tính"), bold: true }}
        ];
        var inner = '<text x="20" y="24" fill="' + T.fg + '" font-size="13.5" font-weight="700">Thanh chiếu Áp lực Lãi suất từ 8 Chỉ số Vĩ mô (-100 Dovish -&gt; +100 Hawkish)</text>';
        inner += '<rect x="' + (cx - maxB) + '" y="40" width="' + (maxB * 2) + '" height="' + (H - 54) + '" rx="6" fill="' + T.subtle + '" opacity="0.55"/>';
        inner += '<line x1="' + cx + '" y1="40" x2="' + cx + '" y2="' + (H - 14) + '" stroke="' + T.border + '" stroke-width="1.5"/>';
        bars.forEach(function (b, i) {{
          var y = 48 + i * 34;
          var bw = Math.max(4, (Math.abs(b.val) / 100) * maxB);
          var col = b.val >= 15 ? T.neg : (b.val <= -15 ? T.pos : T.primary);
          if (i === 2) col = b.val < -15 ? T.warn : T.pos;
          var xB = b.val >= 0 ? cx : (cx - bw);
          inner += '<text x="20" y="' + (y + 15) + '" fill="' + T.fg + '" font-size="' + (b.bold ? "12.5" : "11.5") + '" font-weight="' + (b.bold ? "800" : "600") + '">' + esc(b.label) + '</text>';
          inner += '<rect x="' + xB + '" y="' + y + '" width="' + bw + '" height="20" rx="5" fill="' + col + '" opacity="' + (b.bold ? "1" : "0.85") + '"/>';
          inner += '<text x="' + (cx + maxB + 14) + '" y="' + (y + 14) + '" text-anchor="start" fill="' + col + '" font-size="11.2" font-weight="800">' + (b.val >= 0 ? "+" : "") + Math.round(b.val) + ' (' + esc(b.txt) + ')</text>';
        }});
        var meterWrap = document.getElementById("wrap-rate-meter");
        if (meterWrap) meterWrap.innerHTML = svgWrap("svg-rate-meter", W, H, inner, T);

        // Compute implied stock impacts
        var activeIds = Object.keys(st.implied);
        var totW = activeIds.reduce(function (a, k) {{ return a + st.implied[k]; }}, 0) || 100;
        var ranked = getFilteredStocks().map(function (s) {{
          var sum = 0, top = null;
          activeIds.forEach(function (id) {{
            var w = st.implied[id] / 100;
            var sc = s.scores[id];
            var contrib = sc.score * w;
            sum += contrib;
            if (!top || Math.abs(contrib) > Math.abs(top.c)) top = {{ c: contrib, r: sc.reason, cav: sc.caveat }};
          }});
          return {{ st: s, comb: sum / (totW / 100), top: top }};
        }}).sort(function (a, b) {{ return b.comb - a.comb; }});

        function buildIndRows(list) {{
          if (!list.length) return '<tr><td colspan="4" style="color:var(--muted);">Không có mã phù hợp bộ lọc.</td></tr>';
          return list.map(function (r) {{
            var s = r.st;
            var cCls = r.comb >= 0.4 ? "imp-p2" : (r.comb <= -0.4 ? "imp-n2" : "imp-0");
            var evS = s.ev_upside != null ? ((s.ev_upside >= 0 ? "+" : "") + fmtN(s.ev_upside, 1) + "%") : "N/A";
            return '<tr>' +
              '<td><a href="../' + esc(s.slug) + '/index.html"><strong>' + esc(s.symbol) + '</strong></a><span class="reg-badge">' + esc(shortReg(s.region)) + '</span><br/><span style="font-size:11px;color:var(--muted);">' + esc(s.category) + '</span></td>' +
              '<td><span class="imp-pill ' + cCls + '">' + (r.comb >= 0 ? "+" : "") + fmtN(r.comb, 2) + '</span></td>' +
              '<td><strong>' + (s.score_avg != null ? fmtN(s.score_avg, 1) : "N/A") + '/10</strong><br/><span style="font-size:11px;color:var(--muted);">EV: ' + evS + '</span></td>' +
              '<td>' + (r.top ? esc(r.top.r) + (r.top.cav ? '<div class="caveat-line"><strong>Lưu ý:</strong> ' + esc(r.top.cav) + '</div>' : '') : '-') + '</td></tr>';
          }}).join("");
        }}
        var topW = ranked.filter(function (r) {{ return r.comb > 0; }}).slice(0, 6);
        var topL = ranked.filter(function (r) {{ return r.comb < 0; }}).slice(-6).reverse();
        var wEl = document.getElementById("tbl-ind-win");
        var lEl = document.getElementById("tbl-ind-lose");
        if (wEl) wEl.innerHTML = buildIndRows(topW);
        if (lEl) lEl.innerHTML = buildIndRows(topL);
      }}

      window.applyIndPreset = function (mode) {{
        var p = {{}};
        if (mode === "goldilocks") p = {{ core_pce: 2.1, cpi: 2.3, ppi: 1.8, pmi: 52.0, gdp: 2.3, unemp: 4.1, yc_10_2: 0.55, hy_spread: 330 }};
        else if (mode === "overheat") p = {{ core_pce: 3.1, cpi: 3.4, ppi: 3.8, pmi: 56.5, gdp: 3.2, unemp: 3.6, yc_10_2: -0.30, hy_spread: 360 }};
        else if (mode === "stagflation") p = {{ core_pce: 3.4, cpi: 3.9, ppi: 4.6, pmi: 47.0, gdp: 0.8, unemp: 4.6, yc_10_2: 0.10, hy_spread: 520 }};
        else if (mode === "recession") p = {{ core_pce: 1.7, cpi: 1.8, ppi: 0.2, pmi: 43.0, gdp: -0.4, unemp: 5.4, yc_10_2: 0.85, hy_spread: 720 }};
        else if (mode === "divergence") p = {{ core_pce: 2.7, cpi: 2.9, ppi: 2.6, pmi: 52.5, gdp: 2.6, unemp: 3.9, yc_10_2: 0.35, hy_spread: 380 }};
        Object.keys(p).forEach(function (k) {{ indValues[k] = p[k]; }});
        updateIndicatorViews();
      }};

      window.pushIndicatorsToMulti = function () {{
        var st = computeIndicatorState();
        comboWeights = Object.assign({{}}, st.implied);
        renderComboControls();
        renderMultiShock();
        document.querySelectorAll(".tab-btn").forEach(function (x) {{ x.classList.toggle("active", x.getAttribute("data-tab") === "tab-multi"); }});
        document.querySelectorAll(".tab-pane").forEach(function (x) {{ x.classList.toggle("active", x.id === "tab-multi"); }});
      }};

      function renderAll() {{
        renderChipPicker();
        renderPortfolioDiag();
        renderSingleScenario();
        renderMultiShock();
        renderHeatmap();
        updateIndicatorViews();
        bindTips();
      }}

      document.getElementById("btn-scope-toggle").addEventListener("click", function () {{
        if (!picked.length) {{ alert("Vui lòng chọn ít nhất 1 cổ phiếu trong danh mục của bạn trước."); return; }}
        onlyPortfolio = !onlyPortfolio;
        renderAll();
      }});
      document.getElementById("pick-search").addEventListener("input", renderChipPicker);
      document.getElementById("filter-text").addEventListener("input", function () {{ renderSingleScenario(); renderMultiShock(); renderHeatmap(); updateIndicatorViews(); bindTips(); }});
      document.getElementById("filter-sector").addEventListener("change", function () {{ renderSingleScenario(); renderMultiShock(); renderHeatmap(); updateIndicatorViews(); bindTips(); }});
      document.getElementById("filter-region").addEventListener("change", function () {{ renderSingleScenario(); renderMultiShock(); renderHeatmap(); updateIndicatorViews(); bindTips(); }});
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
          var tid = b.getAttribute("data-tab");
          document.querySelectorAll(".tab-btn").forEach(function (x) {{ x.classList.remove("active"); }});
          document.querySelectorAll(".tab-pane").forEach(function (x) {{ x.classList.remove("active"); }});
          b.classList.add("active");
          document.getElementById(tid).classList.add("active");
          if (tid === "tab-indicators") {{
            try {{ history.replaceState(null, "", "#indicators"); }} catch (e) {{}}
          }}
        }});
      }});
      document.getElementById("btn-theme").addEventListener("click", function () {{
        var isDark = document.documentElement.classList.toggle("dark");
        try {{ localStorage.setItem("tvcp_theme", isDark ? "dark" : "light"); }} catch (e) {{}}
        renderPortfolioDiag();
        renderSingleScenario();
        renderMultiShock();
        updateIndicatorViews();
        bindTips();
      }});

      initIndicatorControls();
      renderComboControls();
      renderAll();
      if (rawHash === "indicators") {{
        document.querySelectorAll(".tab-btn").forEach(function (x) {{ x.classList.toggle("active", x.getAttribute("data-tab") === "tab-indicators"); }});
        document.querySelectorAll(".tab-pane").forEach(function (x) {{ x.classList.toggle("active", x.id === "tab-indicators"); }});
      }}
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
