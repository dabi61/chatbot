# 21 - Full Project Explanation

Tài liệu này không thay thế các spec file khác.
Nó là file giải thích cấp "why" cho toàn bộ dự án:
- tại sao từng bước tồn tại
- từng bước ảnh hưởng các bước sau như thế nào
- bản chất của từng phương pháp là gì
- phương pháp hiện tại có phải tốt nhất tuyệt đối chưa
- nếu thay phương pháp thì điều gì sẽ đổi

Nếu `14_MASTER_IMPLEMENTATION_BRIEF.md` là file "chốt phải làm gì", thì file này là file "giải thích vì sao phải làm như vậy".

---

## 1. Dự án này thực chất là gì

Đây không phải chatbot chung chung.
Đây cũng không phải "AI tư vấn tình cảm" theo nghĩa rộng.

Bản chất của dự án là:
- nhận `10 tin nhắn gần nhất + user profile`
- phân tích ngữ cảnh một cách thận trọng
- sinh ra `3 câu trả lời`
- tự chấm và chọn ra câu tốt nhất
- chạy local trên Android với latency và memory bị giới hạn

Vì vậy, đây là một bài toán hệ thống, không chỉ là bài toán model.
Nó có 4 lớp ràng buộc đi cùng nhau:
- product: output phải thực sự hữu ích cho người dùng
- data: dữ liệu phải nhất quán, sạch và phản ánh hành vi mong muốn
- model: model phải học được cách phân tích, sinh và chọn
- runtime: model phải chạy được trên thiết bị thật, không chỉ trên benchmark

Nếu chỉ tối ưu một lớp mà bỏ qua ba lớp còn lại, kết quả cuối cùng vẫn hỏng.

---

## 2. Triết lý cốt lõi của dự án

Toàn bộ dự án đang đi theo một triết lý khá rõ:

### 2.1 Deployment-first, không phải benchmark-first

Nhiều dự án model bắt đầu bằng câu hỏi "làm sao để model mạnh nhất".
Dự án này bắt đầu bằng câu hỏi "model này cuối cùng phải chạy ở đâu và trong điều kiện nào".

Vì đích cuối là Android local, ngay từ đầu phải nghĩ đến:
- model size
- quantization
- parseability
- latency
- fallback khi JSON lỗi

Điểm mạnh của tư duy này:
- ít phải làm lại ở cuối pipeline
- tránh train ra một model rất đẹp nhưng không deploy được

Điểm yếu:
- nó bó trần chất lượng ngay từ đầu
- có thể làm mất một số phương án mạnh hơn nếu chấp nhận cloud inference

### 2.2 Contract-first

Project này chốt schema, taxonomy và output contract rất sớm.
Lý do là vì dữ liệu, script, eval và runtime đều cần cùng một ngôn ngữ.

Nếu không có contract:
- annotator sẽ gán nhãn khác nhau
- script build dataset sẽ khác assumption
- runtime parser sẽ dễ gãy
- model có thể sinh output khó đánh giá

### 2.3 Data quality trước model sophistication

Một model tốt không cứu được một mục tiêu mơ hồ hoặc dữ liệu nhiễu.
Vì vậy dự án ưu tiên:
- product spec trước
- annotation guideline trước
- baseline trước
- SFT trước
- preference training sau

Đây là lý do `DPO/ORPO` không được đẩy lên quá sớm.

### 2.4 Một model vật lý, hai pass logic

Đây là quyết định trung tâm của dự án.
Mục tiêu là tách tư duy ra làm hai việc:
- pass 1: hiểu tình huống và sinh ứng viên
- pass 2: đánh giá các ứng viên và chọn đáp án

Nhưng vẫn chỉ deploy một model vật lý.

Điểm mạnh:
- đơn giản hơn hai model riêng
- ít tốn RAM hơn
- dễ đồng bộ style và behavior hơn

Điểm yếu:
- model phải tự đánh giá chính đầu ra của nó
- có thể kém hơn một reranker mạnh chuyên biệt

Nó không phải cách tốt nhất tuyệt đối.
Nó là cách cân bằng nhất cho giai đoạn đầu dưới ràng buộc Android local.

---

## 3. Nếu anh hỏi "bước 1" là gì

Có hai cách hiểu:

- Nếu tính theo thứ tự file, bước đầu tiên là `00_README_START_HERE.md`.
  Đây là bước khóa phạm vi và mục tiêu hệ thống.
- Nếu tính theo nghĩa "bước nghiệp vụ đầu tiên", nhiều người sẽ xem `01_PRODUCT_TASK_SPEC.md` là bước 1.
  Đây là bước định nghĩa model được phép làm gì và output tốt là gì.

Trong thực tế, cả hai đều là "bước đầu" và đều ảnh hưởng toàn bộ phần còn lại.

Tóm gọn:
- `00` khóa hướng đi
- `01` khóa bài toán sản phẩm
- nếu hai bước này lệch, mọi bước sau đều tối ưu sai mục tiêu

---

## 4. Chuỗi phụ thuộc của toàn bộ dự án

Thứ tự trong dự án không phải tùy ý.
Nó là một dependency chain.

| Bước | File | Thứ được khóa ở bước này | Vì sao bước sau phụ thuộc vào nó |
|---|---|---|---|
| 00 | README Start Here | phạm vi, target device, kiến trúc lõi | mọi thứ phía sau phải biết đang xây cái gì |
| 01 | Product Task Spec | định nghĩa output tốt/xấu | schema, guideline, eval đều phải bám vào định nghĩa này |
| 02 | Schema And Taxonomy | interface và nhãn chuẩn | annotation, dataset, parser, tests đều cần |
| 03 | Annotation Guideline | cách con người gán nhãn nhất quán | nếu guideline yếu thì data nhiễu |
| 04 | Data Collection And Curation | cách lấy và lọc dữ liệu | chất lượng train/eval phụ thuộc trực tiếp |
| 05 | Baseline And Eval Plan | điểm xuất phát và metric | nếu không có baseline thì không biết train có cải thiện thật không |
| 06 | SFT With Unsloth | giai đoạn tune đầu tiên | model bắt đầu học behavior mong muốn ở đây |
| 07 | Preference Training | tối ưu ranking và preference | chỉ có ý nghĩa sau khi generation đã đủ ổn |
| 08 | GGUF And Android Deployment | format deploy và runtime constraints | mọi artifact cuối cùng phải phù hợp thiết bị thật |
| 09 | Execution Checklist | điều phối triển khai | biến strategy thành công việc có thể làm |
| 10 | Reference Notes | memo nhất quán | giảm drift khi làm việc dài hạn |
| 11 | File By File Walkthrough | giải thích lại 00-10 | giúp implementer đọc nhanh và không hiểu sai |
| 12 | Locked Decisions Register | registry các quyết định đã khóa | ngăn việc thay assumption lặng lẽ |
| 13 | Gap Analysis And Normalization | phát hiện chỗ lệch và chuẩn hóa | ngăn conflict giữa các file |
| 14 | Master Implementation Brief | bản spec hợp nhất | làm mốc triển khai thực tế |
| 15 | Repo Bootstrap Plan | khung repo | biến spec thành cấu trúc làm việc |
| 16 | Data Pipeline Plan | flow dữ liệu thật | biến data architecture thành pipeline chạy được |
| 17 | Training And Eval Plan | flow experiment | biến chiến lược model thành workstream chạy được |
| 18 | Android Runtime Plan | flow app/runtime | nối model với môi trường deploy |
| 19 | Delivery Roadmap | thứ tự thời gian và critical path | giúp biết nên làm gì trước và gì có thể song song |
| 20 | Colab Pro Setup | môi trường train thực thi | biến training plan thành quy trình chạy được |

Nhìn theo chuỗi này sẽ thấy:
- file đầu chủ yếu trả lời "đang xây cái gì"
- file giữa trả lời "dùng dữ liệu và model nào để đạt mục tiêu đó"
- file cuối trả lời "làm sao để nó chạy thật"

---

## 5. Giải thích từng bước chi tiết

## 5.1 Bước 00 - README / Scope Lock

### Bản chất

Đây là bước khóa tầm nhìn hệ thống.
Nó trả lời câu hỏi: "đây có phải chatbot đa năng không, hay là một reply engine có cấu trúc".

### Vì sao phải có bước này

Nếu không chốt scope rất sớm, team sẽ bị kéo theo các hướng khác nhau:
- người thì nghĩ đang làm AI coach
- người thì nghĩ đang làm generator câu thả thính
- người thì nghĩ đang làm ranking system

Kết quả là dữ liệu, metric và model sẽ bị lệch nhau.

### Nó ảnh hưởng bước sau như thế nào

`00` ảnh hưởng trực tiếp đến:
- `01` vì product spec phải bám đúng phạm vi
- `02` vì schema phải mô tả đúng loại đầu ra cần có
- `05` vì eval phải đo đúng thứ mà scope yêu cầu
- `08` vì target Android local đã được khóa từ đây

### Có phải cách tốt nhất chưa

Đối với giai đoạn đầu: có, vì nó chống "scope creep".
Nhưng nó không phải chân lý vĩnh viễn.
Sau khi có người dùng thật, scope có thể phải sửa.

---

## 5.2 Bước 01 - Product Task Spec

### Bản chất

Đây là bước định nghĩa nhiệm vụ sản phẩm.
Nó không bàn về model mạnh yếu, mà bàn về output nào được coi là tốt.

### Vì sao phải có bước này

Model chỉ học được cái mà dự án định nghĩa là đúng.
Nếu "đúng" còn mơ hồ, model sẽ học một target mơ hồ.

Ví dụ:
- thế nào là "tự nhiên"
- khi nào nên flirt nhẹ
- khi nào nên tránh overinvesting
- khi nào nên thận trọng vì tín hiệu mơ hồ

Nếu các điều này không được chốt ở bước 01 thì:
- annotator tự hiểu mỗi người một kiểu
- metric không đo được chất lượng thật
- SFT sẽ tối ưu ngôn ngữ thay vì tối ưu hành vi

### Nó ảnh hưởng bước sau như thế nào

`01` là cha trực tiếp của:
- taxonomy trong `02`
- guideline trong `03`
- rubric eval trong `05`
- sample quality target trong `06`

Nếu bước này sai, toàn bộ pipeline sau có thể rất "đúng kỹ thuật" nhưng sai về sản phẩm.

### Có phải cách tốt nhất chưa

Có, với một hệ thống cần đánh giá hành vi.
Giải pháp thay thế là prototype trước rồi mới định nghĩa sau.
Cách đó nhanh hơn ở tuần đầu, nhưng thường dẫn đến việc sửa lại toàn bộ về sau.

---

## 5.3 Bước 02 - Schema And Taxonomy

### Bản chất

Đây là bước chuẩn hóa ngôn ngữ làm việc của cả hệ thống.
Schema định nghĩa cấu trúc.
Taxonomy định nghĩa vocab khái niệm.

### Vì sao phải có bước này

Một project có con người + script + model + app thì không thể để mỗi bên hiểu dữ liệu khác nhau.

Schema trả lời:
- input có những field nào
- output có những field nào
- field nào bắt buộc
- giá trị nào hợp lệ

Taxonomy trả lời:
- intent có bao nhiêu loại
- mood_user và mood_other có các state nào
- style được mô tả bằng những nhãn nào

### Nó ảnh hưởng bước sau như thế nào

`02` tác động đến:
- `03` vì annotator phải label theo enum này
- `04` vì dataset builder phải validate theo contract này
- `05` vì scoring sheet phải đọc được output này
- `06` vì training samples phải map về format này
- `08` vì app parser chỉ parse được contract này

### Có phải cách tốt nhất chưa

Nó là cách tốt nhất nếu mục tiêu là ổn định và reproducibility.
Nó không phải tốt nhất nếu project còn đang research rất sớm và chưa biết nhãn nào có ích.

Trade-off:
- enum chặt quá thì mất nuance
- enum lỏng quá thì annotation noise tăng

Dự án hiện tại chọn điểm giữa:
- đủ chặt để chạy pipeline
- đủ hẹp để model nhỏ vẫn học được

---

## 5.4 Bước 03 - Annotation Guideline

### Bản chất

Đây là bước biến task definition thành hành vi gán nhãn nhất quán của con người.

### Vì sao phải có bước này

Hai annotator giỏi vẫn có thể gán nhãn khác nhau nếu chỉ dựa vào trực giác.
Đặc biệt với các field khó như:
- `mood_other`
- `signal_summary`
- `best_option_index`

Guideline tồn tại để giảm variance giữa người chấm.

### Nó ảnh hưởng bước sau như thế nào

Nếu guideline kém:
- reviewed samples sẽ nhiễu
- SFT học pattern không nhất quán
- preference data mâu thuẫn
- eval trở nên vô nghĩa

Nói ngắn: guideline yếu là lỗi khuếch đại rất mạnh.

### Có phải cách tốt nhất chưa

Với bài toán cần human judgment, gần như bắt buộc.
Alternative là để model tự generate nhãn rồi human sửa sau.
Cách đó nhanh hơn nhưng dễ kéo theo bias của model ngay từ đầu.

---

## 5.5 Bước 04 - Data Collection And Curation

### Bản chất

Đây là bước quyết định model sẽ học từ loại ví dụ nào.
Không có dữ liệu đúng, mọi kỹ thuật train đều chỉ là khuếch đại dữ liệu sai.

### Vì sao phải có bước này

Project này cực nhạy với:
- privacy
- realism
- data leakage
- class imbalance

Không thể gom đại chat logs rồi train.
Cần:
- ẩn danh
- loại ví dụ quá mơ hồ hoặc quá độc hại
- chia split ổn định
- giữ metadata để truy vết

### Nó ảnh hưởng bước sau như thế nào

`04` quyết định:
- baseline test set có đại diện không
- SFT học đúng behavior hay học shortcut
- preference training có đáng tin không
- model có overfit vào vài style hẹp không

### Có phải cách tốt nhất chưa

Data curation thủ công không phải cách nhanh nhất.
Nhưng với domain này, nó là cách an toàn nhất ở giai đoạn đầu.

Synthetic-only data có thể giúp mở rộng nhanh, nhưng:
- dễ bị "AI viết cho AI học"
- làm model nói tròn trịa nhưng kém thật

Kết luận:
- human-reviewed seed set là cách tốt nhất để khởi động
- synthetic data chỉ nên là bổ sung có kiểm soát

---

## 5.6 Bước 05 - Baseline And Eval Plan

### Bản chất

Đây là bước thiết lập điểm xuất phát và cách đo cải thiện.

### Vì sao phải có bước này

Không có baseline thì không biết:
- model mới tốt hơn hay chỉ khác đi
- prompt tốt hơn hay data tốt hơn
- format ổn hơn nhưng nội dung tệ hơn

Eval không chỉ để chấm điểm model.
Nó còn để bảo vệ team khỏi việc tự thuyết phục mình rằng "hình như tốt hơn".

### Nó ảnh hưởng bước sau như thế nào

`05` là cổng vào của `06` và `07`.
Nếu eval set kém hoặc metric kém:
- SFT có thể tối ưu sai thứ
- preference training có thể được mở quá sớm
- model regression không bị phát hiện

### Có phải cách tốt nhất chưa

Đây là best practice gần như bắt buộc.
Alternative là train trước rồi xem cảm giác output.
Cách đó có thể nhanh hơn nhưng không tái lập được và rất dễ bias.

---

## 5.7 Bước 06 - SFT With Unsloth

### Bản chất

SFT là giai đoạn dạy model bắt chước hành vi mong muốn trên dữ liệu đã chuẩn hóa.
Đây là bước đầu tiên để đưa base model từ "generic assistant" thành "dating reply assistant".

### Vì sao phải có bước này

Base model ban đầu biết ngôn ngữ, nhưng chưa biết task-specific behavior của dự án:
- output JSON đúng contract
- phân tích theo taxonomy đã chọn
- sinh 3 câu trả lời theo đúng style
- không overclaim

SFT là cách nhanh nhất để đưa những pattern này vào model.

### Vì sao dùng Unsloth + LoRA/QLoRA

Vì project đang ở trạng thái:
- model tương đối nhỏ
- ngân sách hạn chế
- cần train trên Colab Pro

Unsloth + LoRA/QLoRA phù hợp vì:
- tiết kiệm VRAM
- nhanh hơn fine-tune full model
- dễ lặp lại nhiều run

### Nó ảnh hưởng bước sau như thế nào

`06` ảnh hưởng trực tiếp đến:
- chất lượng generation trong runtime
- tính ổn định của JSON output
- chất lượng nền để làm preference training
- khả năng export GGUF sau này

Nếu SFT yếu:
- `07` gần như vô ích
- `08` deploy ra máy thật cũng chỉ nhanh hơn một model chưa đủ tốt

### Có phải cách tốt nhất chưa

Đối với giai đoạn fine-tune đầu tiên: gần như có.
Nhưng nó không phải giai đoạn cuối cùng.

SFT mạnh ở:
- format learning
- behavior cloning
- domain adaptation

SFT yếu ở:
- tối ưu nuance ranking giữa vài câu cùng đúng
- ép model thể hiện preference tinh

Đó là lý do `07` tồn tại.

---

## 5.8 Bước 07 - Preference Training

### Bản chất

Đây là bước tối ưu tương đối giữa các output, không chỉ tối ưu "một output đúng".

### Vì sao phải có bước này

Trong dự án này, nhiều câu trả lời có thể đều hợp lệ.
Khác biệt nằm ở:
- câu nào hợp ngữ cảnh hơn
- câu nào ít gồng hơn
- câu nào bám persona hơn
- câu nào nên đứng top 1

Đó là dạng bài toán preference, không chỉ SFT.

### Vì sao không làm bước này ngay

Preference training chỉ có ích khi:
- generation base đã đủ ổn
- dataset chosen/rejected đủ sạch
- ranking thực sự là bottleneck

Nếu mở quá sớm:
- model sẽ học từ preference data nhiễu
- có thể hỏng luôn generation nền

### DPO hay ORPO

Chọn giữa `DPO` và `ORPO` là quyết định implementation detail.
Điểm quan trọng hơn là:
- data preference có sạch không
- prompt và output contract có ổn định không

Về bản chất:
- `DPO` rõ ràng hơn về logic chosen vs rejected
- `ORPO` có thể gọn hơn trong một số setup

Nhưng cả hai đều tệ nếu preference data tệ.

### Có phải cách tốt nhất chưa

Không phải luôn luôn.
Với dataset còn nhỏ, có khi chỉ cần SFT + tốt hơn ở prompt + tốt hơn ở data curation là đủ.

Preference training chỉ là "đúng lúc thì rất giá trị".
Không phải "cứ thêm vào là model sẽ hay hơn".

---

## 5.9 Bước 08 - GGUF And Android Deployment

### Bản chất

Đây là bước chuyển từ model research sang hệ thống có thể chạy trên thiết bị thật.

### Vì sao phải có bước này

Một model tốt trên notebook chưa có giá trị sản phẩm nếu:
- quá chậm
- quá nặng
- hay lỗi parse
- không chịu được runtime constraints

GGUF và Android deployment tồn tại để đưa project từ "thử nghiệm" sang "vận hành".

### Tại sao dùng GGUF

Vì mục tiêu là on-device inference.
GGUF phù hợp cho:
- quantized models
- runtime kiểu llama.cpp ecosystem
- cân bằng giữa tính thực dụng và hiệu năng

### Nó ảnh hưởng bước sau như thế nào

Khi `08` xuất hiện, nó quay ngược lại ảnh hưởng các bước trước:
- prompt phải ngắn vừa đủ
- model size phải phù hợp RAM
- output contract phải parse được nhanh
- 2-pass phải thực tế về latency

Đây là ví dụ rõ nhất của deployment-first:
đích deploy không chỉ là bước cuối, nó chi phối cả pipeline từ trước.

### Có phải cách tốt nhất chưa

Nếu ưu tiên:
- privacy
- local-first
- không tốn phí inference mỗi request

thì đây là hướng rất hợp lý.

Nếu ưu tiên chất lượng model tối đa và chấp nhận cloud, thì không.
Cloud có thể dùng model lớn hơn và đơn giản hóa một số phần runtime, nhưng đổi lại:
- tốn chi phí
- có rủi ro riêng tư
- phụ thuộc mạng

---

## 5.10 Bước 09 - Execution Checklist

### Bản chất

Đây là bước biến ý tưởng thành vận hành.

### Vì sao phải có bước này

Project dài rất dễ rơi vào tình trạng:
- biết cần làm gì nhưng không biết còn thiếu gì
- đã làm nhưng không ghi lại
- lặp lại lỗi vì không có acceptance checklist

Checklist giúp giảm entropy vận hành.

### Nó ảnh hưởng bước sau như thế nào

Không tạo chất lượng model trực tiếp.
Nhưng nó ảnh hưởng mạnh tới:
- tiến độ
- độ tin cậy
- khả năng handoff

### Có phải cách tốt nhất chưa

Với cá nhân làm solo cũng vẫn rất đáng có.
Với team thì gần như bắt buộc.

---

## 5.11 Bước 10 - Reference Notes

### Bản chất

Đây là bộ nhớ ngắn hạn của project.

### Vì sao phải có bước này

Một project có nhiều file dễ drift assumption:
- chỗ này ghi field name kiểu này
- chỗ kia ghi enum kiểu khác
- chỗ nọ ghi scoring formula lệch đi một chút

Reference notes giúp giảm loại drift đó.

### Có phải cách tốt nhất chưa

Không thay thế spec.
Nhưng rất hữu ích để giữ nhất quán khi dự án kéo dài.

---

## 5.12 Bước 11 - File By File Walkthrough

### Bản chất

Đây là tài liệu onboarding.

### Vì sao phải có bước này

`00-10` khá chặt nhưng trải rộng.
Walkthrough giúp người mới hiểu nhanh:
- mỗi file đang làm gì
- file nào khóa quyết định gì
- nên đọc theo thứ tự nào

### Ảnh hưởng xuống dưới

Nó không đổi contract.
Nó giảm hiểu sai contract.

---

## 5.13 Bước 12 - Locked Decisions Register

### Bản chất

Đây là nơi ghi lại những quyết định đã được coi là canonical.

### Vì sao phải có bước này

Khi dự án lớn hơn, một số lỗi không đến từ code mà từ "decision drift".
Ví dụ:
- có người dùng `reviewed/`
- có người lại dùng `annotated/`

Register tồn tại để chặn loại lỗi này.

### Ảnh hưởng xuống dưới

Nó giúp repo, scripts, docs và app giữ cùng assumption.

---

## 5.14 Bước 13 - Gap Analysis And Normalization

### Bản chất

Đây là bước tìm mâu thuẫn giữa các tài liệu và chốt một chuẩn duy nhất.

### Vì sao phải có bước này

Dự án nào đi từ planning docs sang implementation docs cũng có nguy cơ sinh ra:
- field name lệch
- enum lệch
- scoring lệch
- workflow lệch

Normalization đảm bảo một "canonical truth".

### Nó có quan trọng không

Rất quan trọng.
Nhiều project fail không phải vì model yếu, mà vì docs và code không cùng một thế giới.

---

## 5.15 Bước 14 - Master Implementation Brief

### Bản chất

Đây là bản spec hợp nhất dành cho người bắt tay vào xây repo thật.

### Vì sao phải có bước này

Sau khi có `00-13`, cần một file mà implementer có thể mở ra và làm việc mà không phải tự nối 10 file lại trong đầu.

### Ảnh hưởng xuống dưới

`14` là điểm neo của:
- repo bootstrap
- data pipeline
- training pipeline
- Android runtime plan

Nó là file quan trọng nhất về mặt thực thi.

---

## 5.16 Bước 15 - Repo Bootstrap And Scaffolding Plan

### Bản chất

Đây là bước biến spec thành cấu trúc repository.

### Vì sao phải có bước này

Một spec tốt nhưng repo lộn xộn sẽ làm mọi step sau chậm và dễ sai.
Folder structure không phải chi tiết phụ.
Nó là cách encode tư duy hệ thống vào workspace.

### Ảnh hưởng xuống dưới

Repo bootstrap ảnh hưởng:
- nơi đặt dữ liệu
- nơi đặt configs
- nơi đặt scripts
- cách version artifacts

Nếu bố cục repo kém, tốc độ iteration giảm rất mạnh.

---

## 5.17 Bước 16 - Data Pipeline Execution Plan

### Bản chất

Đây là bước operationalize data flow:
`raw -> anonymized -> reviewed -> sft/preference`

### Vì sao phải có bước này

Nếu chỉ dừng ở data architecture mà không có execution plan, team vẫn không biết:
- file nào sinh từ file nào
- bước validate nằm ở đâu
- split được tạo khi nào
- reviewed queue được build ra sao

### Ảnh hưởng xuống dưới

`16` là xương sống của training.
Data pipeline sai thì training pipeline chỉ tái sản xuất lỗi.

---

## 5.18 Bước 17 - Model Training And Eval Execution Plan

### Bản chất

Đây là plan điều hành experiment loop.

### Vì sao phải có bước này

Training không chỉ là chạy một notebook.
Nó là quản lý:
- config version
- dataset version
- checkpoints
- eval summaries
- promotion gate

### Ảnh hưởng xuống dưới

Nó quyết định project có trở thành science hay chỉ là ngẫu hứng.

---

## 5.19 Bước 18 - Android Runtime And Integration Plan

### Bản chất

Đây là bridge giữa ML artifacts và app behavior.

### Vì sao phải có bước này

App team cần biết:
- gọi pass 1 khi nào
- gọi pass 2 khi nào
- parse JSON ra sao
- retry khi lỗi thế nào
- fallback tối thiểu là gì

Nếu thiếu bước này, model tốt vẫn không thành feature ổn định.

---

## 5.20 Bước 19 - Delivery Roadmap And Work Breakdown

### Bản chất

Đây là thời gian hóa project.

### Vì sao phải có bước này

Một project kỹ thuật thường biết rất rõ "cái gì đúng", nhưng không biết "cái gì nên làm trước".
Roadmap giải bài toán đó.

### Nó ảnh hưởng thế nào

Nó giúp:
- biết critical path
- biết việc nào làm song song được
- biết mốc nào cần ra quyết định go/no-go

---

## 5.21 Bước 20 - Google Colab Pro Training Setup

### Bản chất

Đây là câu trả lời thực dụng cho câu hỏi:
"Train ở đâu để vừa đủ mạnh vừa phù hợp ngân sách hiện tại?"

### Vì sao phải có bước này

Nếu không chốt execution environment:
- config chỉ mang tính lý thuyết
- training plan không có nơi chạy
- artifact flow không rõ

Colab Pro phù hợp với giai đoạn hiện tại vì:
- có GPU sẵn
- không cần tự duy trì server
- đủ cho LoRA/QLoRA trên model cỡ này

### Có phải cách tốt nhất chưa

Không phải tuyệt đối.

So với local workstation mạnh:
- Colab rẻ hơn lúc đầu
- nhưng session dễ mất và I/O kém ổn định hơn

So với cloud VM riêng:
- Colab đơn giản hơn
- nhưng ít kiểm soát hơn

Với ngân sách và phase hiện tại, đây là phương án hợp lý nhất.

---

## 6. Giải thích các phương pháp lớn của dự án

## 6.1 Tại sao chọn 1 model vật lý + 2 pass logic

Đây là "cách" trung tâm của dự án.

### Bản chất

Ta không yêu cầu model làm mọi thứ trong một lần sinh.
Ta chia nhiệm vụ ra:
- pass 1: tạo không gian lựa chọn
- pass 2: chọn trong không gian đó

Đây là cách đưa một model nhỏ làm việc có cấu trúc hơn.

### Vì sao cần cách này

Một model nhỏ khi single-pass thường gặp:
- vừa phân tích vừa sinh nên reasoning dễ lẫn với output
- 3 options dễ na ná nhau
- khó đánh giá câu nào thực sự tốt hơn

2-pass giúp tách:
- generative mode
- evaluative mode

### Nó có phải cách tốt nhất chưa

Không tuyệt đối.
So sánh nhanh:

`single-pass`
- nhanh hơn
- ít token hơn
- nhưng khó kiểm soát hơn

`1 model + 2 pass`
- cân bằng giữa quality và simplicity
- phù hợp local runtime hơn 2 model riêng

`2 model riêng`
- có thể mạnh hơn nếu một model specialize cho generation và một model cho ranking
- nhưng nặng hơn, phức tạp hơn, khó deploy hơn

Với Android local, `1 model + 2 pass` là điểm khởi đầu hợp lý nhất.

---

## 6.2 Tại sao output phải là JSON có cấu trúc

### Bản chất

JSON không chỉ để "đẹp".
Nó là contract giữa model và hệ thống.

### Vì sao cần

Nếu output là text tự do:
- app khó parse
- eval khó chấm tự động
- baseline khó so sánh
- lỗi format khó recover

JSON giúp:
- validation bằng schema
- merge pass outputs
- scoring ổn định
- retry/fallback rõ ràng

### Trade-off

JSON làm generation khó hơn.
Model phải vừa nghĩ đúng vừa format đúng.
Nhưng đối với hệ thống cần sản phẩm hóa, trade-off này đáng giá.

---

## 6.3 Tại sao chỉ dùng 10 tin nhắn gần nhất

### Bản chất

Đây là context budgeting.

### Vì sao cần

Không phải cứ thêm context là tốt hơn.
Trên model nhỏ chạy local:
- context dài làm tăng latency
- dễ kéo theo nhiễu
- tăng token cost trong 2-pass runtime

10 tin gần nhất là một heuristic thực dụng:
- đủ cho phần lớn short-term intent
- không quá nặng cho runtime

### Có phải số tối ưu tuyệt đối chưa

Chưa chắc.
Nhưng nó là default hợp lý để bắt đầu.
Sau này có thể benchmark:
- 6 tin
- 10 tin
- 14 tin

Nếu 10 tin cho quality tốt hơn rất ít so với 6 tin mà latency tăng đáng kể, project có thể đổi.

---

## 6.4 Tại sao phải thận trọng và tránh overclaim

### Bản chất

Domain này rất dễ hallucinate ý định của đối phương.

### Vì sao cần

Nếu model quá tự tin:
- lời khuyên sẽ sai
- reply sinh ra có thể awkward
- sản phẩm dễ mất niềm tin

Do đó project cố tình ưu tiên:
- confidence có mức độ
- signal_summary thận trọng
- mood_other không khẳng định quá mức

Đây là quyết định product quan trọng, không chỉ model decision.

---

## 6.5 Tại sao SFT đi trước preference training

### Bản chất

SFT dạy model "làm đúng".
Preference training dạy model "chọn tốt hơn giữa nhiều thứ đều khá đúng".

### Vì sao thứ tự này quan trọng

Nếu model còn chưa biết:
- format JSON
- taxonomy
- cách viết 3 options

thì preference training gần như không có nền để tối ưu.

Vì vậy:
- SFT sửa nền
- preference sửa nuance

---

## 6.6 Tại sao phải có reviewed data thay vì train thẳng từ raw chat

### Bản chất

Raw chat là dữ liệu đời thực.
Reviewed data là dữ liệu đã được project chuyển hóa thành supervision signal.

### Vì sao cần

Raw chat không tự nói cho model biết:
- intent là gì
- mood là gì
- response nào nên chọn

Reviewed data thêm lớp semantic supervision đó.

### Trade-off

Reviewed data đắt hơn.
Nhưng nó đổi chi phí tiền lấy chất lượng gradient.

---

## 6.7 Tại sao phải export GGUF thay vì dừng ở adapter

### Bản chất

Adapter là artifact train.
GGUF là artifact deploy.

### Vì sao cần

Project không kết thúc ở checkpoint.
Nó kết thúc khi app Android gọi được model thật.

Do đó phải có bước biến artifact training thành artifact runtime.

---

## 6.8 Tại sao Colab Pro được chọn cho giai đoạn này

### Bản chất

Đây là lựa chọn execution environment, không phải lựa chọn học thuật.

### Vì sao hợp lý

Nó phù hợp với:
- prototype stage
- LoRA/QLoRA
- ngân sách cá nhân
- nhu cầu lặp nhanh

### Vì sao chưa phải hoàn hảo

Colab có nhược điểm:
- session không bền
- storage không phải source of truth
- cần discipline khi sync artifacts về local repo

Chính vì thế project mới thêm:
- bundle script
- import run script
- run summary renderer

---

## 7. Những phương pháp thay thế và tác động của chúng

## 7.1 Nếu bỏ 2-pass và dùng single-pass

Anh sẽ được:
- latency thấp hơn
- runtime đơn giản hơn

Anh sẽ mất:
- khả năng tách generation khỏi ranking
- kiểm soát chất lượng 3 options
- khả năng audit vì sao chọn option đó

Single-pass không sai.
Nó chỉ phù hợp hơn khi:
- model đủ mạnh
- app ưu tiên tốc độ hơn độ kiểm soát

## 7.2 Nếu dùng 2 model riêng

Anh sẽ có thể đạt:
- generation tốt hơn
- ranking tốt hơn

Nhưng phải trả giá:
- RAM cao hơn
- runtime phức tạp hơn
- deployment khó hơn

Đó là lý do dự án chưa đi hướng này ở phase đầu.

## 7.3 Nếu train cloud-first thay vì local Android-first

Anh có thể dùng model lớn hơn và quality thô có thể tốt hơn.
Nhưng anh sẽ đổi sang:
- chi phí inference dài hạn
- rủi ro privacy
- phụ thuộc mạng

Nếu sản phẩm sau này đổi ràng buộc, đây có thể là hướng đúng.
Nhưng hiện tại nó không khớp mục tiêu gốc.

## 7.4 Nếu dùng synthetic data nhiều hơn

Anh sẽ tăng tốc volume.
Nhưng dễ giảm realism.

Ảnh hưởng điển hình:
- reply nghe đúng cú pháp nhưng thiếu "mùi thật"
- model học phong cách AI-generated

Synthetic nên là công cụ mở rộng có kiểm soát, không nên là nền duy nhất.

## 7.5 Nếu nhảy thẳng vào DPO/ORPO sớm

Có thể trông rất hấp dẫn vì nghe "nâng cấp model".
Nhưng với data ít và nền generation chưa ổn, nó thường:
- tăng variance
- làm output khó đoán hơn
- che mất lỗi data/guideline gốc

Vì vậy hiện tại nó chưa phải bước đầu tiên.

---

## 8. Từng bước sai thì hậu quả dây chuyền ra sao

Đây là phần rất quan trọng.

### Nếu `00-01` sai

Project tối ưu sai bài toán.
Đây là lỗi đắt nhất.

### Nếu `02` sai

Toàn hệ thống nói các thứ khác tên nhau.
Đây là lỗi kiến trúc.

### Nếu `03` sai

Data reviewed nhiễu.
Đây là lỗi measurement.

### Nếu `04` sai

Model học dữ liệu lệch hoặc bẩn.
Đây là lỗi nguyên liệu.

### Nếu `05` sai

Team không biết model có thực sự tiến bộ hay không.
Đây là lỗi đánh giá.

### Nếu `06` sai

Model nền không học được behavior cơ bản.
Đây là lỗi adaptation.

### Nếu `07` sai

Model có thể regress dù có vẻ tinh chỉnh cao cấp hơn.
Đây là lỗi optimization timing.

### Nếu `08` sai

Mọi thứ trước đó có thể đẹp trên giấy nhưng không chạy trên máy thật.
Đây là lỗi sản phẩm hóa.

---

## 9. Hiện tại cách này có phải tốt nhất chưa

Câu trả lời trung thực là: chưa phải tốt nhất tuyệt đối.
Nhưng nó là cách tốt nhất hiện tại dưới ràng buộc hiện tại.

Ràng buộc hiện tại là:
- muốn chạy local trên Android
- muốn giữ privacy
- muốn có output có cấu trúc
- muốn train với ngân sách thực dụng
- muốn build theo kiểu có thể kiểm soát và debug được

Vì các ràng buộc đó, lựa chọn hiện tại hợp lý là:
- contract-first
- human-reviewed seed data
- baseline trước
- SFT trước
- preference sau nếu thật sự cần
- 1 model vật lý + 2 pass logic
- export GGUF
- train bằng Colab Pro ở giai đoạn này

Nếu ràng buộc đổi, đáp án tốt nhất cũng đổi.
Ví dụ:
- nếu chấp nhận cloud, có thể chọn model lớn hơn và bỏ bớt tối ưu runtime
- nếu có nhiều dữ liệu preference, có thể đẩy mạnh DPO/ORPO hơn
- nếu device mạnh hơn, có thể benchmark context dài hơn hoặc model lớn hơn

---

## 10. Cách đọc dự án để không bị ngợp

Nếu là người mới, nên đọc theo thứ tự:

1. `21_FULL_PROJECT_EXPLANATION.md`
2. `14_MASTER_IMPLEMENTATION_BRIEF.md`
3. `15`, `16`, `17`, `18`, `19`, `20`
4. quay lại `00-10` khi cần xem chi tiết nguồn gốc quyết định

Lý do:
- file này cho anh mô hình tư duy
- `14` cho anh spec hợp nhất
- `15-20` cho anh cách thực thi
- `00-10` cho anh lý do gốc và chi tiết nguồn

---

## 11. Kết luận ngắn gọn

Dự án này không đi theo hướng "train model thật mạnh rồi tính sau".
Nó đi theo hướng:

1. định nghĩa đúng bài toán
2. chuẩn hóa contract
3. tạo dữ liệu reviewed có nghĩa
4. đo baseline trước
5. dùng SFT để đưa model vào task
6. chỉ dùng preference training khi đã có lý do rõ
7. ép mọi quyết định quay về target Android local

Bản chất của cách làm này là:
- giảm rủi ro hệ thống
- tăng khả năng debug
- ưu tiên tính sản phẩm hóa

Nó không phải cách "hoành tráng" nhất.
Nhưng nó là cách bền nhất để đi từ plan sang một hệ thống thật sự chạy được.
