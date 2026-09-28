# Script thuyết trình: Phần 2, ontology (slide 10 đến 23)

Lời nói để trình bày phần ontology trong buổi báo cáo tiến độ. Phần trong khung trích dẫn là lời nói. Ghi chú *in nghiêng* là chỉ dẫn: chỉ vào đâu, câu nào cần nói chậm, thiếu giờ thì bỏ gì. Số slide theo file `docs/slides/VERDICT_progress_2026-09-28_v3.pptx`; tiêu đề slide giữ nguyên tiếng Anh như trên slide.

Thời lượng: khoảng 9 phút. Các slide có dấu **[rút gọn]** là phần giữ lại khi chỉ có khoảng 4 phút.

---

## Slide 10. 2a. Ontology: What It Is For (khoảng 1 phút) [rút gọn]

> Phần thứ hai là ontology. Ontology ở đây là quy chuẩn biển báo QCVN 41:2024, được viết lại dưới dạng mà chương trình đọc được. Nó cho biết có những biển nào, mỗi biển có nghĩa gì, biển phụ thay đổi điều gì, mỗi biển hết hiệu lực ở đâu, và khi hai biển cùng áp dụng thì biển nào được ưu tiên.
>
> Nhóm cần ontology vì ba lý do.
>
> Thứ nhất, nó giữ cho mô hình ngôn ngữ trả lời trong khuôn khổ của luật. Mô hình chỉ được trả lời bằng những mã biển, biển phụ và lý do kết thúc mà ontology cho phép với biển đó. Câu trả lời nằm trong một tập đóng như vậy thì kiểm tra được; câu trả lời tự do thì không.
>
> Thứ hai, đây là nguồn chung cho mọi phần của hệ thống: tên lớp của detector, mẫu câu trả lời của mô hình, bước kiểm tra, các luật logic và công cụ gán nhãn đều được sinh ra từ cùng một bộ file.
>
> Thứ ba, bản thân ontology cũng cho ra một kết quả: bảng cho biết camera hành trình kiểm chứng được những quy định nào. Trong 27 biển có vùng hiệu lực hoặc có lệnh cấm, 9 biển quan sát được trực tiếp, 16 biển ước lượng được nhưng có sai số, và 2 biển không bao giờ kiểm chứng được từ video: biển hạn chế chiều cao và biển cấm còi. Với hai biển này, hệ thống luôn từ chối kết luận.

*Nhấn mạnh ý thứ nhất: đây là lý do chính cần ontology.*

## Slide 11. 2b. Where the Knowledge Comes From (khoảng 45 giây)

> Toàn bộ kiến thức lấy từ văn bản gốc: Thông tư 51/2024 kèm QCVN 41, dài 403 trang, tải từ Cổng thông tin Chính phủ. Nhóm dùng sáu phần của văn bản. Quan trọng nhất là Điều 26: điều này quy định biển cấm có hiệu lực từ đâu tới đâu. Điều 4 quy định thứ tự ưu tiên giữa các loại báo hiệu; các Phụ lục B, D và F cho biết ý nghĩa của từng biển và từng biển phụ.
>
> Nhóm cũng dùng danh sách lớp của bộ dữ liệu detector công khai, để ánh xạ mỗi lớp sang một mã QCVN.
>
> Khi lời văn mâu thuẫn, nhóm theo hình vẽ trong quy chuẩn. Ví dụ, Điều 22.1 liệt kê P.103b và P.103c theo thứ tự ngược với Hình B.3. Hình vẽ cho thấy P.103c là "cấm ô tô rẽ trái", và nhóm dùng theo hình vẽ.

*Nếu thiếu giờ: chỉ nói câu đầu và ví dụ P.103c.*

## Slide 12. 2c. How It Is Built (khoảng 45 giây) [rút gọn]

> Nhóm xây ontology theo từng biển một: đọc điều khoản, rồi viết cho mỗi biển một file YAML, kèm câu trích từ quy chuẩn.
>
> *(chỉ vào khung YAML)* Đây là mục của biển P.130, "cấm dừng xe và đỗ xe". Mục này ghi rằng biển cấm dừng và đỗ xe, vùng hiệu lực thuộc kiểu "segment", và vùng hiệu lực kết thúc ở nút giao, ở biển DP.135, hoặc ở vị trí quy định cho dừng đỗ xe. Mục cũng liệt kê sáu biển phụ mà P.130 nhận, và nguồn: Điều 26.8 và Phụ lục B.30 b, trang 23 và 93, kèm câu trích.
>
> Một chương trình đọc file sẽ từ chối những tổ hợp mà quy chuẩn không cho phép. Ví dụ, biển cấm đi vào mà lại có điểm kết thúc thì bị từ chối, vì Điều 26.3 nói loại biển này không có vùng hiệu lực.
>
> Dòng cuối ghi `verified: false`: mục này vẫn phải được thành viên phụ trách ontology duyệt lại. Tôi sẽ quay lại điểm này ở cuối phần.

## Slide 13. The Whole Ontology as One Graph (khoảng 1 phút) [rút gọn]

> Đồ thị này được vẽ tự động từ các file YAML, nên luôn khớp với dữ liệu. Những biển có quan hệ giống hệt nhau được gộp vào một ô.
>
> Năm khung ở trên và ở dưới là năm kiểu vùng hiệu lực. Hàng ở giữa là tất cả những chỗ mà một vùng hiệu lực có thể kết thúc: ô màu tối là biển kết thúc, ô màu xanh là sự kiện trên đường. Mũi tên xanh có nghĩa là "vùng hiệu lực của biển này có thể kết thúc ở đây". Mũi tên đỏ nét đứt là luật ưu tiên.
>
> Ví dụ *(chỉ vào P.127)*, biển giới hạn tốc độ có thể hết hiệu lực ở nút giao, ở biển DP.134 hoặc DP.135, hoặc khi gặp một biển giới hạn tốc độ mới.

## Slide 14 và 15. The Ontology Browser (khoảng 1 phút)

> Để dùng hằng ngày, nhóm sinh thêm một trình duyệt ontology, làm theo kiểu các trình duyệt Gene Ontology. Trình duyệt có 143 khái niệm và 481 quan hệ, chia thành tám nhóm.
>
> *(slide 14)* Bên trái là ô tìm kiếm và cây duyệt. Ở giữa, khái niệm đang chọn có các khái niệm cha ở trên và các khái niệm con ở dưới. Các quan hệ khác xếp thành từng làn bên phải: vùng hiệu lực kết thúc ở đâu, biển nhận những biển phụ nào, biển nào làm nó hết hiệu lực, và nó được trích từ điều khoản nào. Bên phải là thông tin chi tiết, có câu trích từ luật và các ghi chú còn chờ duyệt.
>
> *(slide 15)* Tab thứ hai vẽ toàn bộ ontology thành một bản đồ, mỗi nhóm một màu.

*Nếu có máy chiếu và mạng: mở link trình duyệt, gõ "P.130" để demo trực tiếp thay cho hai slide này. Nếu thiếu giờ: bỏ slide 15.*

## Slide 16. Not Every Prohibition Ends at a Junction (khoảng 1 phút) [rút gọn]

> Đây là điều quan trọng nhất nhóm rút ra khi đọc quy chuẩn. Bản nháp đầu tiên của nhóm cho rằng mọi biển cấm đều hết hiệu lực ở nút giao kế tiếp. Điều 26 nói khác. Có sáu kiểu vùng hiệu lực:
>
> - biển kiểu "segment", như giới hạn tốc độ hay cấm đỗ xe, hết hiệu lực ở nút giao kế tiếp hoặc ở biển hết cấm;
> - biển cấm rẽ và cấm quay đầu chỉ áp dụng tại nút giao ngay sau biển;
> - biển cấm đi vào không có vùng hiệu lực: nó chỉ cấm đi vào đoạn đường đó;
> - biển kiểu "distance", như cấm còi, áp dụng trong đoạn dài ghi trên biển phụ S.501;
> - biển khu đông dân cư R.420 có hiệu lực tới biển R.421, và nút giao không làm nó kết thúc;
> - còn biển hết cấm thì không tạo vùng hiệu lực; nó kết thúc vùng hiệu lực của các biển khác.
>
> Thêm một chi tiết: ngõ, ngách, hẻm hay lối vào cơ quan không làm lệnh cấm kết thúc. Điều 26.9 yêu cầu phải đặt lại biển cấm sau một nút giao thật, nhưng không yêu cầu điều đó sau ngõ hẻm hay lối vào. Như vậy đi qua ngõ hẻm thì lệnh cấm vẫn còn hiệu lực. Nhóm mô hình hoá ngõ hẻm thành một sự kiện riêng, và bộ tìm nút giao phải phân biệt được hai loại này.

*Đây là slide quan trọng nhất của phần ontology, nói chậm.*

## Slide 17 đến 22. Layer by Layer (khoảng 2 phút 30 giây)

> Ontology có sáu tầng. Tôi đi nhanh qua từng tầng.

**Slide 17, tầng 1: danh mục biển.**

> Tầng này cho biết có những biển nào, và lớp nào của detector ứng với biển nào. 39 trên 82 lớp đã có mã QCVN. 43 lớp còn lại đều có ghi lý do: 14 lớp còn phải tra mã, 27 lớp nằm ngoài phạm vi mốc này, và 2 lớp là đèn giao thông chứ không phải biển báo. 12 lớp biển giới hạn tốc độ đều ứng với P.127, và mỗi lớp cho biết luôn giá trị tốc độ, từ 10 đến 120 km/h.

**Slide 18, tầng 2: ý nghĩa của từng biển.**

> Mỗi biển chính có một quy phạm (cấm, bắt buộc hoặc thông tin) và hành vi mà nó nói tới. 26 biển cấm một hành vi, 4 biển chỉ mang tính thông tin, như các biển hết cấm, và 1 biển là bắt buộc: biển khu đông dân cư.

**Slide 19, tầng 3: biển phụ, lấy P.130 làm ví dụ.**

> Lấy P.130 làm ví dụ: biển này nhận sáu biển phụ, mỗi biển phụ quy định một phần của lệnh cấm. S.501 quy định độ dài vùng hiệu lực, S.508 quy định khung giờ áp dụng. Biển phụ có chữ thì đọc bằng OCR; biển phụ chỉ hướng và biển phụ loại xe thì cần một bộ phân loại hình. Nếu mô hình trả lời rằng một biển có biển phụ mà biển đó không nhận, bước kiểm tra sẽ loại câu trả lời.

**Slide 20, tầng 4: vùng hiệu lực kéo dài tới đâu, vẫn với P.130.**

> P.130 là biển kiểu "segment". Vùng hiệu lực kết thúc ở điểm đầu tiên mà xe gặp trong các điểm sau: nút giao, biển DP.135, vị trí quy định cho dừng đỗ xe, hoặc hết đoạn dài ghi trên S.501 nếu có biển phụ này. Khung màu đỏ là ngõ hẻm: xe đi qua ngõ hẻm thì lệnh cấm vẫn tiếp tục.

**Slide 21, tầng 5: các sự kiện.**

> Bên trái là các sự kiện trên đường mà hệ thống tìm. Bên phải là biển hết cấm nào kết thúc những biển nào: DP.135 kết thúc mười biển cấm, DP.134 kết thúc biển giới hạn tốc độ, R.421 kết thúc khu đông dân cư và biển tốc độ ban đêm.
>
> Có một sự kiện được đánh dấu là giả định: "gặp biển mới cùng loại", tức là biển giới hạn tốc độ mới thay cho biển cũ. Điều 26 không ghi điều này là một cách kết thúc. Nhóm suy ra từ Phụ lục B.27, và đã đánh dấu để duyệt lại.

**Slide 22, tầng 6: thứ tự ưu tiên.**

> Điều 4 quy định loại báo hiệu nào được ưu tiên: người điều khiển giao thông trên đèn tín hiệu, đèn tín hiệu trên biển báo, biển báo trên vạch kẻ đường. Báo hiệu tạm thời được ưu tiên hơn báo hiệu cố định cùng loại. Giữa các biển với nhau: trong đoạn có biển tốc độ ban đêm thì biển giới hạn tốc độ thường được ưu tiên; trong khu đông dân cư thì biển giới hạn tốc độ được ưu tiên về tốc độ, còn các quy định khác của khu đông dân cư vẫn áp dụng.

*Nếu thiếu giờ: gộp slide 17 đến 22 thành một câu: "Ontology có sáu tầng: danh mục biển, ý nghĩa, biển phụ, vùng hiệu lực, sự kiện và thứ tự ưu tiên. Slide 19 và 20 lấy biển P.130 làm ví dụ." rồi chuyển sang slide 23.*

## Slide 23. Checks and Status (khoảng 1 phút) [rút gọn]

> Ontology được kiểm tra tự động. Chương trình đọc file từ chối những gì quy chuẩn không cho phép. Nhóm viết 48 tình huống kiểm thử cho các luật logic, trong đó 29 tình huống lấy thẳng từ các điều khoản của quy chuẩn và chạy với ontology thật. Nhóm cũng cố tình làm hỏng từng luật trong 12 luật logic, mỗi lần một luật, và lần nào cũng có ít nhất một kiểm thử phát hiện ra.
>
> Về hiện trạng: ontology có 37 mục, mỗi mục đều có điều khoản, số trang và câu trích, phủ 39 trên 82 lớp của detector. Việc lớn nhất còn lại là dòng cuối: chưa có mục nào trong 37 mục được người phụ trách ontology duyệt. Đây là việc đầu tiên của tuần 1 và tuần 2; duyệt xong nhóm gắn phiên bản 0.1.

*Nói thẳng con số 0/37, đừng giấu: đây là bản nháp có trích dẫn, chưa phải bản đã duyệt.*

> Đó là phần ontology. Tiếp theo là phần kiến trúc.

---

## Câu hỏi có thể gặp và câu trả lời ngắn

**"Lần trước nhóm nói là ASP. Vậy đây là ontology ASP hay ontology QCVN?"**

> Cả hai, nhưng là hai tầng khác nhau. Ontology là kiến thức lấy từ QCVN 41, lưu dưới dạng YAML. Một bộ dịch chuyển ontology thành các fact ASP, ví dụ `ends_at("P.130", "intersection")`. Luật tính vùng hiệu lực là luật chung, không nhắc tới biển cụ thể nào: "vùng hiệu lực kết thúc ở điểm kết thúc hợp lệ đầu tiên". Chỉ các luật ưu tiên mới nhắc tên biển, vì Phụ lục B.27a và D.17 nêu đích danh các biển đó. Bộ giải ASP chạy các luật trên các fact này. Nhóm giữ ontology ở dạng YAML vì ASP chỉ là một trong những nơi dùng nó; bảng ánh xạ của detector, mẫu câu trả lời của mô hình và công cụ gán nhãn cũng được sinh ra từ đó.

**"Điều 26.9 nói chính xác điều gì?"**

> Nếu đoạn đường có lệnh cấm đi qua nút giao thì phải đặt lại biển cấm sau nút giao, trừ khi đó là chỗ giao với ngõ, ngách, hẻm, lối ra vào cơ quan, đơn vị, hoặc lối đi chung vào một khu đất. Vì sau ngõ hẻm không cần đặt lại biển, nhóm hiểu là lệnh cấm vẫn tiếp tục khi đi qua đó. Bước suy luận cuối này là cách hiểu của nhóm, văn bản không viết thành câu như vậy, nên nó nằm trong danh sách cần duyệt.

**"Vì sao chỉ làm biển cấm?"**

> Vì đây là nhóm biển mà quy chuẩn quy định rõ vùng hiệu lực, ở Điều 26. Biển nguy hiểm và biển chỉ dẫn không có vùng hiệu lực theo nghĩa đó. Biển hiệu lệnh và biển chỉ dẫn nằm trong phần việc sau này.

**"Làm sao biết các mục trong ontology là đúng?"**

> Mỗi mục đều trích điều khoản và số trang. Chương trình đọc file cùng 48 tình huống kiểm thử kiểm tra rằng các mục nhất quán với nhau và với Điều 26. Việc còn thiếu là một người đối chiếu từng mục với văn bản gốc; việc này làm trong tuần 1 và tuần 2.

**"Nếu detector nhận sai mã biển thì sao?"**

> Mô hình được xem ba dự đoán đứng đầu của detector, không chỉ dự đoán đầu tiên. Nếu câu trả lời cuối cùng vi phạm luật của biển đã chọn, bước kiểm tra hoặc các luật logic sẽ loại nó và hệ thống từ chối kết luận. Còn việc gói bằng chứng có nên giữ những sự kiện hợp lệ với mọi dự đoán hay không là một trong các quyết định nhóm chưa chốt (slide 29).

**"Vì sao P.121 và P.126 hiện là 'no entry yet'?"**

> Hai biển này được nhắc tên trong quy chuẩn, ở phần nói về biển DP.133 và DP.135, nhưng không có trong bộ dữ liệu detector, nên nhóm chưa viết mục cho chúng. Chúng được giữ làm chỗ trống để quan hệ "biển nào kết thúc biển nào" đầy đủ.

**"'Gặp biển mới cùng loại' có trong luật không?"**

> Không có trong Điều 26 như một cách kết thúc. Phụ lục B.27 yêu cầu đặt biển tốc độ trung gian khi hạ tốc độ, và điều đó chỉ có nghĩa nếu biển mới thay giá trị của biển cũ. Nhóm đánh dấu đây là giả định mô hình hoá, cần duyệt lại.
