// Round-trip a Humanoit Alembic through the UE 5.9 Alembic SDK.
// Only the test geometry and identifiers are transferred. Recompute target UVs in UE.
#include <Alembic/AbcGeom/All.h>
#include <Alembic/AbcCoreOgawa/All.h>
#include <filesystem>
#include <fstream>
#include <iostream>
using namespace Alembic::AbcGeom;
namespace fs = std::filesystem;
int main(int argc,char** argv){
 if(argc!=4) return 1;
 const bool write=std::string(argv[1])=="write";
 if(!write && std::string(argv[1])!="read") return 2;
 const auto base=fs::path(argv[2]);
 const std::string id=argv[3];
 if (id.find_first_not_of("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")!=std::string::npos) return 3;
 const auto bin=base/"logs"/(id+".bin"), abc=base/"exports"/(id+".abc");
 if(!write){
    IArchive archive(Alembic::AbcCoreOgawa::ReadArchive(),abc.string());
    std::ofstream out(bin,std::ios::binary);
    auto top=archive.getTop();
    if(top.getNumChildren()==1)top=top.getChild(0);
    for(size_t k=0;k<top.getNumChildren();k++){
        ICurves c(top,top.getChildHeader(k).getName());
        auto &sch=c.getSchema();
        auto sample=sch.getValue();
        auto pts=sample.getPositions();
        auto sizes=sample.getCurvesNumVertices();
        auto w=sch.getWidthsParam().getExpandedValue().getVals();
        if (w->size()!=pts->size() || sizes->size()<1) return 4;
        int n=(int)sizes->size(),m=(*sizes)[0];
        if(n*m!=pts->size()) return 5;
        std::cout<<c.getName()<<" "<<n<<" "<<m<<" width "<<(*w)[0]<<std::endl;
        out.write((char*)&n,4);out.write((char*)&m,4);
        for(size_t i=0;i<pts->size();i++){
            out.write((const char*)&(*pts)[i],12);
            out.write((const char*)&(*w)[i],4);
        }
    }
    return out.good()?0:6;
 }
 if(fs::exists(abc))return 7;
 std::ifstream in(bin,std::ios::binary);
 if(!in)return 8;
 OArchive archive(Alembic::AbcCoreOgawa::WriteArchive(),abc.string());
 for(int k=0;k<2;k++){
    int n,m;
    in.read((char*)&n,4);in.read((char*)&m,4);
    if(!in || n!=(k==0?480:12000) || m!=24) return 9;
    std::vector<V3f> pos(n*m);std::vector<float> width(n*m);
    std::vector<int> sizes(n,m),group(n,0),guides(n,k==0?1:0),ids(n);
    for(int i=0;i<n;i++)ids[i]=(k?480:0)+i;
    for(int i=0;i<n*m;i++){
        in.read((char*)&pos[i],12);in.read((char*)&width[i],4);
    }
    if(!in)return 10;
    OCurves curves(archive.getTop(),k?"RenderStrands":"Guides");
    OCurvesSchema::Sample sample;
    sample.setType(kLinear);sample.setWrap(kNonPeriodic);
    sample.setPositions(P3fArraySample(pos));sample.setCurvesNumVertices(Int32ArraySample(sizes));
    sample.setWidths(OFloatGeomParam::Sample(FloatArraySample(width),kVertexScope));
    auto &sch=curves.getSchema();
    sch.set(sample);
    auto params=sch.getArbGeomParams();
    for(auto pair:{std::make_pair("groom_guide",&guides),std::make_pair("groom_group_id",&group),std::make_pair("groom_id",&ids)}){
        OInt32GeomParam prop(params,pair.first,false,kUniformScope,1);
        prop.set(OInt32GeomParam::Sample(Int32ArraySample(*pair.second),kUniformScope));
    }
 }
 return 0;
}
