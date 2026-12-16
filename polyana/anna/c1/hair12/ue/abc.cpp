#include <Alembic/AbcGeom/All.h>
#include <Alembic/AbcCoreOgawa/All.h>
#include <fstream>
#include <iostream>
using namespace Alembic::AbcGeom;
int main(){
 const char* names[]={"Chestnut","Pearl","Honey","Gold","Violet"};
 {
 OArchive ar(Alembic::AbcCoreOgawa::WriteArchive(),"Anna12D.abc");
 std::ifstream in("data.bin",std::ios::binary);
 for(int k=0;k<5;k++){
 int n; in.read((char*)&n,4);
 std::vector<V3f> pts(n*38); std::vector<float> width(n*38);
 std::vector<int> sizes(n,38), ids(n,k);
 for(int i=0;i<n*38;i++){in.read((char*)&pts[i],12);in.read((char*)&width[i],4);}
 if(!in)return 2;
 OCurves curves(ar.getTop(),names[k]);
 auto& sch=curves.getSchema();
 OCurvesSchema::Sample sample;
 sample.setType(kLinear);sample.setWrap(kNonPeriodic);sample.setPositions(P3fArraySample(pts));sample.setCurvesNumVertices(Int32ArraySample(sizes));
 sample.setWidths(OFloatGeomParam::Sample(FloatArraySample(width),kVertexScope));
 sch.set(sample);
 OInt32GeomParam grp(sch.getArbGeomParams(),"groom_group_id",false,kUniformScope,1);
 grp.set(OInt32GeomParam::Sample(Int32ArraySample(ids),kUniformScope));
 }}
 IArchive ar(Alembic::AbcCoreOgawa::ReadArchive(),"Anna12D.abc");
 std::ofstream out("readback.bin",std::ios::binary);
 for(int k=0;k<5;k++){
 ICurves c(ar.getTop(),names[k]);auto s=c.getSchema().getValue();
 auto p=s.getPositions();auto w=c.getSchema().getWidthsParam().getExpandedValue().getVals();
 std::cout<<names[k]<<" "<<p->size()<<" "<<w->size()<<std::endl;
 for(size_t i=0;i<p->size();i++){out.write((char*)&(*p)[i],12);out.write((char*)&(*w)[i],4);}
 }}
