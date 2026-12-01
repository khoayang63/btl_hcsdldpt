/* static/js/wiki-content.js — Detailed botanical knowledge & step-by-step CBIR formula guides */
window.CBLIR = window.CBLIR || {};

window.CBLIR.wikiData = {
  species: {
    APPL: {
      leafType: "Lá đơn (Simple leaf), mọc cách trên cành",
      overview:
        "Lá táo tây (Malus domestica, họ Hoa hồng — Rosaceae) có phiến lá hình bầu dục đến hình trứng cân đối, mặt trên xanh đậm hơi mịn, mặt dưới thường có lớp lông tơ mỏng giúp giữ ẩm.",
      steps: [
        { title: "Quan sát dáng phiến tổng thể", text: "Phiến lá bầu dục cân đối, chiều rộng lớn nhất nằm gần giữa hoặc hơi lệch về gốc lá (khác với dáng thon dài như mũi mác của Đào)." },
        { title: "Soi chi tiết mép lá", text: "Mép lá răng cưa đều (serrate/crenate) với đầu răng hơi tù hoặc tròn, không sắc nhọn và to bản như Dâu tây." },
        { title: "Kiểm tra hệ gân lông chim", text: "Một gân chính (midrib) rõ ở giữa, các gân phụ tỏa đối xứng hoặc so le ra sát mép lá." },
        { title: "Đối chiếu chỉ số CBLIR", text: "Solidity cao (~0.90) vì không xẻ thùy; Circularity ở mức trung bình khá (~0.58) do mép răng cưa làm tăng chu vi nhẹ." },
      ],
      confusedWith: "Anh đào (Cherry) và Ớt chuông (Pepper). Khác với Pepper (mép trơn 100%), Apple có răng cưa rõ; khác với Cherry (mặt lá nhẵn bóng sáp, gân phụ song song đều hơn), lá Apple thường dày và nhám nhẹ hơn.",
    },
    CHER: {
      leafType: "Lá đơn (Simple leaf), mọc cách, thường có tuyến mật nhỏ ở cuống lá",
      overview:
        "Lá anh đào (Prunus avium, họ Rosaceae) nổi bật bởi bề mặt lá nhẵn bóng do lớp cutin sáp, dáng bầu dục thuôn dài và các cặp gân phụ chạy thẳng song song rất rõ nét.",
      steps: [
        { title: "Nhìn dáng phiến thuôn bầu dục", text: "Phiến lá hình bầu dục đến trứng ngược (elliptic to obovate), đỉnh lá vót nhọn rõ." },
        { title: "Soi mép răng cưa kép", text: "Mép lá có răng cưa kép nhỏ mịn (doubly serrate) chạy liên tục quanh viền." },
        { title: "Kiểm tra bề mặt & hệ gân", text: "Thường có 8 cặp gân phụ trở lên chạy song song rõ ràng hướng ra mép; bề mặt trơn láng ít lông tơ." },
        { title: "Đối chiếu chỉ số CBLIR", text: "Bề mặt nhẵn khiến GLCM Homogeneity cao và phân bố Uniform LBP rất đặc trưng (đạt 84% P@5 trên Bộ 2A)." },
      ],
      confusedWith: "Táo tây (Apple) và Đào (Peach). Cherry khác Apple ở bề mặt bóng mượt và răng cưa sắc hơn; rộng bản hơn nhiều so với lá mũi mác hẹp của Peach.",
    },
    GRAP: {
      leafType: "Lá đơn xẻ thùy chân vịt (Palmately lobed simple leaf)",
      overview:
        "Lá nho (Vitis vinifera, họ Nho — Vitaceae) có kích thước lớn, gốc lá hình tim lõm sâu nơi gắn cuống và chia thành 3–5 thùy xòe rộng như bàn tay.",
      steps: [
        { title: "Nhận diện ngay gốc tim & 3–5 thùy", text: "Đường bao ngoài có các khe lõm rõ rệt chia phiến thành 3–5 thùy chân vịt." },
        { title: "Kiểm tra hệ gân chân vịt (Palmate)", text: "5 gân chính tỏa hình nan quạt trực tiếp từ điểm nối cuống lá (duy nhất trong 8 loài có kiểu gân chân vịt điển hình)." },
        { title: "Soi mép răng tam giác to", text: "Mép lá có các răng cưa thô, góc cạnh to bản không đều (coarsely dentate/serrate)." },
        { title: "Đối chiếu chỉ số CBLIR", text: "Circularity thấp (~0.46) và Solidity giảm rõ (~0.85) do khe xẻ thùy + răng cưa lớn; đạt 84% P@5 trên Bộ 2A." },
      ],
      confusedWith: "Cà chua (Tomato) khi cùng có độ tròn thấp. Tuy nhiên Nho là lá đơn xòe tròn dạng bàn tay (gân chân vịt), còn Cà chua xẻ rãnh sâu bất đối xứng theo trục dọc (gân lông chim).",
    },
    PEAC: {
      leafType: "Lá đơn hình mũi mác (Lanceolate simple leaf)",
      overview:
        "Lá đào (Prunus persica, họ Rosaceae) có dáng thuôn dài đặc trưng như mũi mác, thường hơi gấp nhẹ theo chiều dọc gân giữa và đỉnh lá vuốt nhọn rất dài.",
      steps: [
        { title: "Kiểm tra tỷ lệ dài/rộng", text: "Phiến lá hẹp và kéo dài rõ rệt (lanceolate), hai mép cong thuôn đều về phía đỉnh nhọn dài." },
        { title: "Soi mép răng cưa cực mịn", text: "Mép lá răng cưa nhỏ sắc mịn (serrulate) chạy đều từ gốc tới ngọn." },
        { title: "Quan sát mạng gân lông chim vòng", text: "Gân giữa nổi rõ, các gân phụ mảnh xếp dày và nối vòng gần mép lá (brachidodromous)." },
        { title: "Đối chiếu chỉ số CBLIR", text: "Circularity thấp (~0.44) do hình dáng kéo dài, giúp tách biệt rõ khỏi nhóm lá bầu dục tròn." },
      ],
      confusedWith: "Anh đào (Cherry) ở một số mẫu lá non. Lá Đào hẹp bản hơn, đỉnh kéo dài hơn và sắc xanh thường ngả vàng hơn nhẹ (Hue trung bình ~39).",
    },
    PEPP: {
      leafType: "Lá đơn nguyên vẹn (Simple entire leaf)",
      overview:
        "Lá ớt chuông (Capsicum annuum, họ Cà — Solanaceae) là loài điển hình nhất cho kiểu mép lá trơn hoàn toàn (entire margin), phiến bầu dục thuôn có chóp nhọn mượt.",
      steps: [
        { title: "Kiểm tra mép lá trơn 100%", text: "Đường bao mép lá liên tục, nhẵn mịn tuyệt đối, hoàn toàn không có răng cưa hay khía thùy." },
        { title: "Quan sát dáng bầu dục chóp nhọn", text: "Phiến lá thuôn đều, đỉnh lá vót nhọn (acuminate tip), bề mặt khá mịn và bóng nhẹ." },
        { title: "Nhìn hệ gân phụ mờ", text: "Gân chính rõ, gân phụ lông chim uốn cong mềm nhưng ít gồ ghề hơn Khoai tây hay Dâu tây." },
        { title: "Đối chiếu chỉ số CBLIR", text: "Circularity cao nhất trong 8 loài (~0.66) và Solidity rất cao (~0.92) nhờ đường bao mượt không khuyết lõm; đạt 84% P@5." },
      ],
      confusedWith: "Khoai tây (Potato) và Táo tây (Apple). Khác Apple ở mép trơn không răng cưa; khác Potato ở bề mặt lá mịn hơn nhiều (LBP ít nhiễu nhám hơn).",
    },
    POTA: {
      leafType: "Lá chét của lá kép lông chim (Pinnately compound leaflet)",
      overview:
        "Lá khoai tây (Solanum tuberosum, họ Cà — Solanaceae) có phiến hình trứng rộng/bầu dục, đặc trưng mạnh nhất là bề mặt biểu bì thô ráp, có lông tơ mịn và mạng gân phụ chìm nổi rất rõ.",
      steps: [
        { title: "Quan sát bề mặt sần sùi có lông", text: "Phiến lá dày, bề mặt gồ ghề nhám nhẹ với các đường gân cấp 2–3 in hằn rõ thành ô mạng lưới." },
        { title: "Soi kiểu mép lá", text: "Mép lá nguyên (trơn) hoặc hơi lượn sóng nhẹ, không có răng cưa sắc như Dâu tây." },
        { title: "Kiểm tra dạng phiến trứng rộng", text: "Phiến bầu dục rộng bản, gốc lá đôi khi hơi lệch bất đối xứng đặc trưng của lá chét." },
        { title: "Đối chiếu chỉ số CBLIR", text: "Kết cấu bề mặt cực kỳ đặc trưng: khi kết hợp Uniform LBP 59D (Bộ 2A), Khoai tây đạt 100% Precision@5 trên tập kiểm thử!" },
      ],
      confusedWith: "Ớt chuông (Pepper) nếu chỉ nhìn hình bao ngoài. Bổ sung đặc trưng kết cấu (GLCM + Uniform LBP) tách biệt 2 loài này gần như tuyệt đối.",
    },
    STRA: {
      leafType: "Lá chét của lá kép 3 thùy (Trifoliate compound leaflet)",
      overview:
        "Lá dâu tây (Fragaria × ananassa, họ Rosaceae) dễ nhận diện nhờ viền răng cưa rất to, sắc nhọn đều đặn và mạng gân phụ lông chim nổi cộm sâu tạo rãnh rõ rệt trên phiến.",
      steps: [
        { title: "Soi mép răng cưa to bản", text: "Răng cưa lớn, sâu và sắc nhọn dọc 2/3 phía trên mép lá (đầu mỗi răng thường có lỗ tiết nước hydathode)." },
        { title: "Nhìn dáng trứng ngược / hình thoi", text: "Gốc lá hẹp thuôn về cuống, phần trên mở rộng tạo dáng obovate đặc trưng." },
        { title: "Quan sát gân lông chim nổi cộm", text: "Các gân phụ chạy xiên song song thẳng tới đỉnh từng răng cưa, tạo độ tương phản sáng–tối rất mạnh." },
        { title: "Đối chiếu chỉ số CBLIR", text: "GLCM Contrast và HOG gradient dọc mép rất nổi bật nhờ răng cưa to + gân sâu; đạt 80% P@5 trên Bộ 2A." },
      ],
      confusedWith: "Táo tây (Apple) khi lá nhỏ. Dâu tây có răng cưa to hơn hẳn, gân phụ hằn sâu hơn và phần gốc lá thắt nhọn hơn.",
    },
    TOMA: {
      leafType: "Lá chét xẻ thùy sâu của lá kép lông chim (Deeply lobed leaflet)",
      overview:
        "Lá cà chua (Solanum lycopersicum, họ Cà — Solanaceae) có cấu trúc đường bao phức tạp nhất trong 8 loài: mép khía răng nhọn và xẻ thùy sâu ngoằn ngoèo bất đối xứng.",
      steps: [
        { title: "Quan sát đường bao xẻ rãnh sâu", text: "Phiến lá bị cắt xẻ sâu thành nhiều thùy nhỏ bất đối xứng dọc theo trục gân chính." },
        { title: "Soi mép khía răng sắc", text: "Mép lá lượn sóng kết hợp răng nhọn không đều (crenate to deeply lobed)." },
        { title: "Kiểm tra bề mặt phủ lông tuyến", text: "Mặt lá hơi nhám, màu xanh sẫm, mạng gân phân nhánh phức tạp." },
        { title: "Đối chiếu chỉ số CBLIR", text: "Chu vi tăng đột biến so với diện tích → Circularity và Solidity thuộc nhóm thấp nhất, giúp nhận diện cấu trúc xẻ thùy rõ rệt." },
      ],
      confusedWith: "Nho (Grape) ở các mẫu xẻ thùy vừa. Nho xòe tròn 3–5 thùy đối xứng hình quạt (gân chân vịt), còn Cà chua thuôn dọc và xẻ thùy bất đối xứng.",
    },
  },

  formulas: {
    hsv_moments: {
      title: "HSV Color Moments (6D)",
      subtitle: "Mục 3.1.2 — Đặc trưng thống kê màu sắc cốt lõi (Bộ 1)",
      formula: "\\mu_c = \\frac{1}{N}\\sum_{i=1}^{N} x_{c,i}, \\quad \\sigma_c = \\sqrt{\\frac{1}{N}\\sum_{i=1}^{N}(x_{c,i} - \\mu_c)^2}, \\quad c \\in \\{H, S, V\\}",
      symbols: [
        "\\(N\\): tổng số pixel nằm bên trong mặt nạ phiến lá (loại bỏ hoàn toàn nền).",
        "\\(x_{c,i}\\): giá trị kênh màu \\(c\\) tại pixel thứ \\(i\\) (Hue: 0–180, Saturation: 0–255, Value: 0–255).",
        "\\(\\mu_c, \\sigma_c\\): kỳ vọng trung bình (tông màu chủ đạo) và độ lệch chuẩn (mức độ pha tạp/đốm màu).",
      ],
      steps: [
        { title: "Chuyển đổi không gian màu BGR → HSV", text: "Tách sắc độ thuần túy (Hue) và độ bão hòa (Saturation) ra khỏi cường độ chiếu sáng (Value)." },
        { title: "Lọc pixel bằng Binary Mask", text: "Chỉ giữ lại tập pixel thuộc phiến lá (mask > 0), tránh màu nền làm lệch trung bình." },
        { title: "Tính Mean và Std trên 3 kênh", text: "Mỗi kênh H, S, V cho 2 giá trị (Mean, Std) → đóng gói thành vector cực gọn 6 chiều." },
      ],
      example: "Ví dụ: một lá Táo tây có Hue trung bình μ_H = 59.1 (xanh lục đậm) và σ_H = 18.9 (đồng đều); lá có nhiều đốm bệnh nâu vàng sẽ có σ_H và σ_S tăng cao rõ rệt.",
      prosCons: "Ưu điểm: chỉ 6 chiều, tính tức thời và kháng thay đổi độ sáng tốt hơn RGB. Hạn chế: đa số lá cây đều màu xanh diệp lục nên cần kết hợp Shape & Texture.",
    },
    hue_rgb_hist: {
      title: "Hue Histogram (180D) & RGB Histogram (96D)",
      subtitle: "Mục 3.1.1 & 3.1.2 — Biểu đồ phân bố màu chuẩn hóa L1",
      formula: "h(k) = \\frac{1}{N}\\sum_{i=1}^{N}\\mathbf{1}[H_i = k], \\quad \\sum_{k=0}^{179} h(k) = 1",
      symbols: [
        "\\(h(k)\\): tỷ lệ pixel vùng lá rơi vào mức sắc độ (bin) thứ \\(k\\).",
        "\\(\\sum h(k) = 1\\): chuẩn hóa L1 giúp so sánh công bằng giữa lá diện tích lớn và lá diện tích nhỏ.",
        "RGB Histogram 96D: chia mỗi kênh R, G, B thành 32 bins rồi nối lại (32 × 3 = 96 chiều).",
      ],
      steps: [
        { title: "Đếm tần suất từng bin màu trong vùng lá", text: "Với Hue, đếm số pixel rơi vào từng góc màu 0..179; với RGB, đếm trên 32 khoảng sáng của từng kênh R, G, B." },
        { title: "Chuẩn hóa L1 về phân bố xác suất", text: "Chia toàn bộ histogram cho tổng số pixel vùng lá để tổng các bin bằng đúng 1.0." },
        { title: "So khớp bằng độ đo phân bố", text: "Dùng Chi-Square, Histogram Intersection hoặc Bhattacharyya để đo độ trùng khớp phân bố màu." },
      ],
      example: "Kết quả thực nghiệm trên 40 ảnh query của hệ thống: RGB Histogram 96D chỉ đạt mAP@5 = 49.45% (nhạy sáng), khi chuyển sang Hue Histogram 180D tăng vọt lên 66.73% (+17.28%).",
      prosCons: "Ưu điểm: giữ nguyên hình dạng phân bố màu (bắt được nhiều đỉnh màu cùng lúc). Hạn chế: bỏ qua hoàn toàn vị trí không gian và hình dạng đường bao lá.",
    },
    morphology_4d: {
      title: "Chỉ số Hình thái học (Geometric Morphology — 4D)",
      subtitle: "Mục 3.3.1 — Đặc trưng hình dạng cốt lõi (Bộ 1)",
      formula: "\\text{AR} = \\frac{W}{H}, \\quad \\text{Circ} = \\frac{4\\pi A}{P^2}, \\quad \\text{Sol} = \\frac{A}{A_{\\text{hull}}}, \\quad \\text{Ext} = \\frac{A}{W \\cdot H}",
      symbols: [
        "\\(A, P\\): diện tích (Area) và chu vi (Perimeter) của đường bao ngoài lớn nhất (Contour).",
        "\\(A_{\\text{hull}}\\): diện tích đa giác bao lồi nhỏ nhất ôm trọn phiến lá (Convex Hull).",
        "\\(W, H\\): chiều rộng và chiều cao khung chữ nhật bao quanh lá (Bounding Box).",
      ],
      steps: [
        { title: "Tách đường bao ngoài từ Binary Mask", text: "Dùng cv2.findContours trên mặt nạ BiRefNet_lite để lấy đường bao chính xác tới từng răng cưa." },
        { title: "Tính các đại lượng hình học cơ sở", text: "Đo Area, Perimeter, Convex Hull (dây chun căng quanh lá) và Bounding Box." },
        { title: "Suy ra 4 tỷ số bất biến tỷ lệ", text: "Vì đều là tỷ số (không có đơn vị pixel), 4 chỉ số không đổi khi phóng to/thu nhỏ ảnh." },
      ],
      example: "Hình tròn lý tưởng có Circ = 1.0, Sol = 1.0. Trong CSDL: Ớt chuông (mép trơn) có Circ = 0.66, Sol = 0.92; ngược lại Nho/Cà chua (xẻ thùy) có Circ giảm xuống ~0.46 và Sol ~0.85.",
      prosCons: "Ưu điểm: cực kỳ trực quan, dễ giải thích cho giảng viên (Explainable AI). Hạn chế: phụ thuộc mạnh vào chất lượng mask (nhờ BiRefNet_lite khắc phục triệt để).",
    },
    hog_1764d: {
      title: "Histogram of Oriented Gradients (HOG — 1764D)",
      subtitle: "Mục 3.3.2 — Bộ mô tả đường viền mép lá (Bộ 2B)",
      formula: "m(x,y) = \\sqrt{I_x^2 + I_y^2}, \\quad \\theta(x,y) = \\arctan\\!\\left(\\frac{I_y}{I_x}\\right), \\quad \\hat{\\mathbf{b}} = \\frac{\\mathbf{b}}{\\sqrt{\\|\\mathbf{b}\\|_2^2 + \\varepsilon^2}}",
      symbols: [
        "\\(I_x, I_y\\): đạo hàm cường độ sáng theo phương ngang và phương dọc tại pixel \\((x, y)\\).",
        "\\(m, \\theta\\): độ lớn cạnh và góc hướng gradient (chia vào 9 bins từ 0° đến 180°).",
        "\\(7 \\times 7\\) block chồng lấn \\(\\times\\; (2\\times 2\\text{ cell}) \\times 9\\text{ hướng} = 1764\\) chiều.",
      ],
      steps: [
        { title: "Chuẩn hóa ảnh xám vùng lá về 64×64", text: "Áp mask giữ nguyên phiến lá rồi co về kích thước chuẩn 64×64 px." },
        { title: "Tính Gradient (độ lớn & góc hướng)", text: "Mép lá và gân chính tạo ra các vector gradient có độ lớn m rất mạnh." },
        { title: "Tích lũy vào lưới ô (Cell 8×8)", text: "Ảnh 64×64 chia thành 8×8 cell; mỗi cell gom góc hướng vào 9 bins có trọng số m." },
        { title: "Chuẩn hóa theo khối (Block 2×2, L2-Hys)", text: "Gộp 2×2 cell thành 1 block trượt chồng lấn 1 cell để kháng biến đổi ánh sáng cục bộ, rồi nối thành vector 1764D." },
      ],
      example: "Mép trơn của Ớt chuông tạo gradient biến thiên mượt theo cung tròn; mép răng cưa sắc của Dâu tây tạo nhiều đỉnh góc hướng đột ngột dọc viền → Bộ 2B đạt mAP@5 = 78.41%.",
      prosCons: "Ưu điểm: nắm bắt hình dáng mép lá sắc bén nhất trong nhóm truyền thống. Hạn chế: số chiều lớn (1764D) và hơi nhạy với góc xoay lá.",
    },
    glcm_6d: {
      title: "Gray-Level Co-occurrence Matrix (GLCM — 6D)",
      subtitle: "Mục 3.2.1 — Ma trận đồng xuất hiện mức xám cho hệ gân lá (Bộ 1)",
      formula: "\\text{Contrast} = \\sum_{i,j}(i-j)^2 P(i,j), \\quad \\text{Hom} = \\sum_{i,j}\\frac{P(i,j)}{1+|i-j|}, \\quad \\text{ASM} = \\sum_{i,j} P(i,j)^2",
      symbols: [
        "\\(P(i,j)\\): xác suất xuất hiện cặp pixel có mức xám \\(i\\) và \\(j\\) cách nhau khoảng \\(d\\) theo góc \\(\\theta\\).",
        "Hệ thống lượng tử hóa ảnh xám về 32 mức, tính trung bình trên \\(d \\in \\{1, 3\\}\\) và 4 hướng \\(0^\\circ, 45^\\circ, 90^\\circ, 135^\\circ\\).",
        "6 chỉ số: Contrast, Dissimilarity, Homogeneity, ASM, Energy (\\(=\\sqrt{\\text{ASM}}\\)), Correlation.",
      ],
      steps: [
        { title: "Lượng tử hóa ảnh xám về 32 mức", text: "Giảm từ 256 mức xuống 32 mức (chia nguyên cho 8) để ma trận 32×32 cô đặc và ổn định thống kê." },
        { title: "Đếm cặp mức xám theo 4 hướng & 2 khoảng cách", text: "Đếm tần suất xuất hiện cạnh nhau của mọi cặp (i, j) trên vùng khung lá." },
        { title: "Chuẩn hóa ma trận thành xác suất P(i, j)", text: "Chia toàn bộ ma trận cho tổng số cặp để tổng phần tử bằng 1.0." },
        { title: "Rút trích 6 chỉ số Haralick", text: "Lá có gân nổi sâu tạo nhiều cặp |i−j| lớn → Contrast cao, Homogeneity thấp; lá nhẵn bóng thì ngược lại." },
      ],
      example: "Trên ma trận GLCM heatmap: lá nhẵn mịn tập trung năng lượng sát đường chéo chính (i ≈ j); lá gân cộm (Strawberry, Potato) tỏa rộng ra hai bên đường chéo.",
      prosCons: "Ưu điểm: bất biến góc xoay khi lấy trung bình 4 hướng, gọn 6 chiều. Hạn chế: nắm bắt kết cấu vĩ mô tốt hơn vi kết cấu biểu bì nhỏ.",
    },
    lbp_59d: {
      title: "Uniform Local Binary Patterns (LBP — 59D)",
      subtitle: "Mục 3.2.2 — Vi kết cấu biểu bì phiến lá (Bộ 2A)",
      formula: "\\text{LBP}_{P,R}(x_c, y_c) = \\sum_{p=0}^{P-1} s(g_p - g_c)\\,2^p, \\quad s(z) = \\begin{cases}1 & z \\ge 0\\\\ 0 & z < 0\\end{cases}",
      symbols: [
        "\\(g_c\\): mức xám pixel trung tâm; \\(g_p\\): mức xám 8 pixel láng giềng xung quanh (\\(P=8, R=1\\)).",
        "Mẫu \"Uniform\": chuỗi nhị phân vòng 8-bit có tối đa 2 lần chuyển bit (0→1 hoặc 1→0), tương ứng cạnh, góc, chấm.",
        "Có đúng 58 mẫu uniform + 1 bin gom toàn bộ mẫu không đồng nhất = 59 chiều.",
      ],
      steps: [
        { title: "Lấy vòng 8 láng giềng quanh mỗi pixel", text: "So sánh từng pixel láng giềng g_p với pixel tâm g_c: lớn hơn hoặc bằng ghi 1, nhỏ hơn ghi 0." },
        { title: "Tạo mã nhị phân 8-bit", text: "Ghép 8 bit theo chiều kim đồng hồ thành một mã cục bộ mô tả hình dạng bề mặt ngay tại điểm đó." },
        { title: "Nén về 59 mẫu Uniform", text: "Gom các mẫu nhiễu ngẫu nhiên (>2 lần chuyển bit) vào bin thứ 59 để giảm chiều từ 256 xuống 59 và chống nhiễu." },
        { title: "Xây histogram chuẩn hóa L1 trên vùng lá", text: "Đếm phân bố 59 mã trên vùng mask > 0 tạo thành vector kết cấu 59D." },
      ],
      example: "Giả sử tâm g_c = 50, 8 láng giềng là [60, 62, 55, 40, 35, 30, 42, 58] → chuỗi bit 11100001 (chỉ 2 lần chuyển bit → mẫu Uniform biểu diễn một cạnh rõ!). Bộ 2A (Core + LBP 75D) đạt đỉnh mAP@5 = 81.40%.",
      prosCons: "Ưu điểm: kháng tuyệt đối biến đổi độ sáng đơn điệu, cực mạnh trong phân biệt độ nhám/lông tơ bề mặt lá.",
    },
    cosine: {
      title: "Độ tương đồng Cosine (Cosine Similarity)",
      subtitle: "Độ đo góc giữa 2 vector đặc trưng — Đạt mAP@5 cao nhất (81.4%)",
      formula: "\\cos(\\mathbf{u}, \\mathbf{v}) = \\frac{\\mathbf{u} \\cdot \\mathbf{v}}{\\|\\mathbf{u}\\|_2 \\cdot \\|\\mathbf{v}\\|_2}, \\quad d_{\\text{cos}} = 1 - \\cos(\\mathbf{u}, \\mathbf{v})",
      symbols: [
        "\\(\\mathbf{u} \\cdot \\mathbf{v} = \\sum_i u_i v_i\\): tích vô hướng hai vector đã chuẩn hóa Z-Score.",
        "\\(\\|\\mathbf{u}\\|_2 = \\sqrt{\\sum_i u_i^2}\\): độ dài Euclidean (chuẩn L2) của vector.",
      ],
      steps: [
        { title: "Chuẩn hóa Z-Score hai vector", text: "Đưa mọi chiều về cùng thang đo (trung bình 0, độ lệch chuẩn 1)." },
        { title: "Tính tích vô hướng & chuẩn L2", text: "Đo mức độ cùng hướng giữa hai vector trong không gian D chiều." },
        { title: "Quy đổi sang khoảng cách & %", text: "Cosine = 1.0 nghĩa là 2 lá cùng hướng hoàn toàn (100% tương đồng, khoảng cách = 0)." },
      ],
      example: "Với u = [1, 2] và v = [2, 4] (cùng tỷ lệ, khác biên độ): cos(u, v) = (1×2 + 2×4) / (√5 × √20) = 10 / 10 = 1.0 → tương đồng 100%!",
      prosCons: "Rất hiệu quả trên không gian nhiều chiều (75D, 394D, 1780D) vì tập trung vào \"tương quan tỷ lệ\" giữa các đặc trưng thay vì độ lớn tuyệt đối.",
    },
    euclidean: {
      title: "Khoảng cách Euclidean chuẩn hóa (L2)",
      subtitle: "Khoảng cách đường chim bay trong không gian đặc trưng",
      formula: "d_{L2}(\\mathbf{u}, \\mathbf{v}) = \\sqrt{\\frac{1}{D}\\sum_{i=1}^{D}(u_i - v_i)^2}, \\quad \\text{Sim} = 100 \\cdot e^{-d_{L2}/1.5}",
      symbols: [
        "\\(D\\): số chiều của vector (chia cho \\(\\sqrt{D}\\) để khoảng cách không bị phình to khi tăng số chiều).",
        "Hàm phân rã mũ \\(e^{-d/1.5}\\) ánh xạ khoảng cách \\([0, \\infty)\\) sang phần trăm tương đồng \\((0\\%, 100\\%]\\).",
      ],
      steps: [
        { title: "Tính hiệu từng chiều (u_i − v_i)", text: "Đo độ lệch trên từng đặc trưng đã chuẩn hóa Z-Score." },
        { title: "Bình phương, lấy trung bình và căn bậc hai", text: "Chiều nào lệch lớn sẽ bị phạt mạnh hơn do phép bình phương." },
        { title: "Gắn trọng số nhóm (với Bộ 1 — 16D)", text: "d_total = w_shape·d_shape + w_texture·d_texture + w_color·d_color." },
      ],
      example: "Với u = [0.5, 1.0] và v = [0.5, 2.0] (D=2): d_L2 = √(((0)² + (-1)²) / 2) = √0.5 ≈ 0.7071 → Sim = 100·e^(-0.7071/1.5) ≈ 62.4%.",
      prosCons: "Trực quan hình học, hỗ trợ linh hoạt trọng số Shape/Texture/Color; hơi nhạy nếu một chiều có nhiễu lớn.",
    },
    manhattan: {
      title: "Khoảng cách Manhattan (L1 / City-Block)",
      subtitle: "Tổng trị tuyệt đối độ lệch từng chiều",
      formula: "d_{L1}(\\mathbf{u}, \\mathbf{v}) = \\frac{1}{D}\\sum_{i=1}^{D}|u_i - v_i|, \\quad \\text{Sim} = 100 \\cdot e^{-d_{L1}/1.2}",
      symbols: [
        "\\(|u_i - v_i|\\): chênh lệch tuyệt đối trên chiều thứ \\(i\\), không bình phương.",
      ],
      steps: [
        { title: "Lấy trị tuyệt đối hiệu từng chiều", text: "Mọi chiều đóng góp tuyến tính vào khoảng cách tổng." },
        { title: "Tính trung bình trên D chiều", text: "Giữ giá trị ổn định bất kể kích thước vector." },
        { title: "Quy đổi phần trăm tương đồng", text: "d_L1 càng gần 0 thì hai lá càng giống nhau." },
      ],
      example: "Với u = [0.5, 1.0] và v = [0.5, 2.0] (D=2): d_L1 = (|0| + |-1|) / 2 = 0.50 → Sim = 100·e^(-0.5/1.2) ≈ 65.9%.",
      prosCons: "Bền vững hơn Euclidean khi ảnh lá có vết rách sâu hoặc đốm sáng bất thường gây outlier ở 1–2 chiều.",
    },
    chi_square: {
      title: "Khoảng cách Chi-Square (χ²)",
      subtitle: "Độ đo chuẩn cho Hue Histogram (180D) & RGB Histogram (96D)",
      formula: "d_{\\chi^2}(\\mathbf{p}, \\mathbf{q}) = \\frac{1}{2}\\sum_{i=1}^{B}\\frac{(p_i - q_i)^2}{p_i + q_i + \\varepsilon}",
      symbols: [
        "\\(p_i, q_i\\): xác suất tại bin thứ \\(i\\) của hai histogram đã chuẩn hóa L1.",
        "\\(\\varepsilon = 10^{-8}\\): hằng số nhỏ tránh chia cho 0 khi cả hai bin đều rỗng.",
      ],
      steps: [
        { title: "Chuẩn hóa L1 hai histogram", text: "Bảo đảm tổng các bin của p và q đều bằng 1.0." },
        { title: "Chia bình phương sai lệch cho tổng (p_i + q_i)", text: "Giúp các bin có sắc tố nhỏ (như đốm vàng/đỏ) không bị lấn át bởi bin màu xanh chủ đạo." },
        { title: "Cộng tổng và nhân 0.5", text: "Giá trị nằm trong [0, 1]; 0 nghĩa là hai biểu đồ màu khớp hệt nhau." },
      ],
      example: "Nếu bin xanh lục có p=0.40, q=0.36 → đóng góp 0.5×(0.04)²/0.76 = 0.00105; còn nếu bin đốm vàng p=0.05, q=0.01 → đóng góp 0.5×(0.04)²/0.06 = 0.0133 (nhạy sắc tố hiếm gấp 12 lần!).",
      prosCons: "Cho kết quả tốt nhất trên Hue Histogram (mAP@5 = 66.73%) so với Intersection (63.09%).",
    },
    intersection: {
      title: "Histogram Intersection",
      subtitle: "Đo trực tiếp phần diện tích chồng lấn giữa hai biểu đồ màu",
      formula: "S_{\\cap}(\\mathbf{p}, \\mathbf{q}) = \\sum_{i=1}^{B}\\min(p_i, q_i) \\in [0, 1], \\quad d_{\\cap} = 1 - S_{\\cap}",
      symbols: [
        "\\(\\min(p_i, q_i)\\): phần tỷ lệ màu chung tại bin thứ \\(i\\).",
      ],
      steps: [
        { title: "So từng cặp bin tương ứng", text: "Chọn giá trị nhỏ hơn giữa p_i và q_i tại mỗi bin màu." },
        { title: "Cộng toàn bộ phần giao nhau", text: "Vì Σp_i = Σq_i = 1, tổng phần giao nằm gọn trong [0, 1] → nhân 100 ra ngay % tương đồng." },
      ],
      example: "Nếu p = [0.6, 0.3, 0.1] và q = [0.5, 0.4, 0.1]: S_∩ = min(0.6,0.5) + min(0.3,0.4) + min(0.1,0.1) = 0.5 + 0.3 + 0.1 = 0.90 (90% tương đồng).",
      prosCons: "Cực nhanh, trực quan (tương ứng phần diện tích trùng nhau khi xếp chồng 2 biểu đồ), kháng một phần che khuất.",
    },
    bhattacharyya: {
      title: "Khoảng cách Bhattacharyya",
      subtitle: "Đo mức độ chồng lấn phân bố xác suất bằng trung bình hình học",
      formula: "BC(\\mathbf{p}, \\mathbf{q}) = \\sum_{i=1}^{B}\\sqrt{p_i\\,q_i}, \\quad d_B(\\mathbf{p}, \\mathbf{q}) = \\sqrt{1 - BC(\\mathbf{p}, \\mathbf{q})}",
      symbols: [
        "\\(BC(\\mathbf{p}, \\mathbf{q}) \\in [0, 1]\\): hệ số Bhattacharyya (Bhattacharyya Coefficient).",
      ],
      steps: [
        { title: "Tính căn bậc hai tích từng bin √(p_i · q_i)", text: "Đo trung bình hình học mật độ xác suất chung tại mỗi bin." },
        { title: "Cộng tổng ra hệ số BC", text: "BC = 1 khi hai phân bố trùng khớp tuyệt đối; BC = 0 khi hoàn toàn rời nhau." },
        { title: "Tính khoảng cách d_B = √(1 − BC)", text: "Thỏa mãn các tính chất chuẩn hóa gọn trong đoạn [0, 1]." },
      ],
      example: "Nếu p = [0.5, 0.5] và q = [0.5, 0.5]: BC = √0.25 + √0.25 = 1.0 → d_B = 0 (100% tương đồng).",
      prosCons: "Ổn định toán học, không bị chia cho 0 như Chi-Square và bất biến với sự chênh lệch kích thước mẫu sau chuẩn hóa L1.",
    },
  },
};
